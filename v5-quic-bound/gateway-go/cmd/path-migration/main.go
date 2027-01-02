package main

import (
	"context"
	"crypto/tls"
	"crypto/x509"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"time"

	"github.com/quic-go/quic-go"
	"github.com/quic-go/quic-go/http3"
	"github.com/quic-go/quic-go/qlog"
)

type record struct {
	Type string `json:"type"`
	ExperimentID string `json:"experiment_id,omitempty"`
	Authority string `json:"authority,omitempty"`
	Tenant string `json:"tenant,omitempty"`
	ConnectionHandle string `json:"connection_handle,omitempty"`
	Protocol string `json:"protocol,omitempty"`
	LocalAddress string `json:"local_address,omitempty"`
	OldLocalAddress string `json:"old_local_address,omitempty"`
	NewLocalAddress string `json:"new_local_address,omitempty"`
	PathValidated bool `json:"path_validated,omitempty"`
	PathSwitched bool `json:"path_switched,omitempty"`
}

func request(ctx context.Context, cc *http3.ClientConn, authority, id string) (map[string]any,error) {
	req,err:=http.NewRequestWithContext(ctx,http.MethodGet,"https://"+authority+"/probe?qb_id="+id,nil)
	if err!=nil{return nil,err}
	resp,err:=cc.RoundTrip(req)
	if err!=nil{return nil,err}
	defer resp.Body.Close()
	body,err:=io.ReadAll(resp.Body)
	if err!=nil{return nil,err}
	if resp.StatusCode!=http.StatusOK{return nil,fmt.Errorf("HTTP status %d: %s",resp.StatusCode,string(body))}
	var decoded map[string]any
	if err=json.Unmarshal(body,&decoded);err!=nil{return nil,err}
	return decoded,nil
}

func main(){
	port:=flag.Int("port",8443,"gateway UDP port")
	cert:=flag.String("cert","certs/lab.pem","trusted lab certificate")
	output:=flag.String("output","out/path-migration.jsonl","JSONL output")
	keylogPath:=flag.String("keylog","out/path-migration-keylog.txt","TLS key log output")
	flag.Parse()
	pem,err:=os.ReadFile(*cert);if err!=nil{log.Fatal(err)}
	roots:=x509.NewCertPool();if !roots.AppendCertsFromPEM(pem){log.Fatal("could not load lab CA")}
	udp1,err:=net.ListenUDP("udp4",&net.UDPAddr{IP:net.ParseIP("127.0.0.1")});if err!=nil{log.Fatal(err)}
	defer udp1.Close()
	udp2,err:=net.ListenUDP("udp4",&net.UDPAddr{IP:net.ParseIP("127.0.0.2")});if err!=nil{log.Fatal(err)}
	defer udp2.Close()
	tr1:=&quic.Transport{Conn:udp1};defer tr1.Close()
	tr2:=&quic.Transport{Conn:udp2};defer tr2.Close()
	keylog,err:=os.OpenFile(*keylogPath,os.O_CREATE|os.O_TRUNC|os.O_WRONLY,0600);if err!=nil{log.Fatal(err)};defer keylog.Close()
	tlsConf:=&tls.Config{MinVersion:tls.VersionTLS13,RootCAs:roots,ServerName:"tenant-a.lab.test",NextProtos:[]string{http3.NextProtoH3},KeyLogWriter:keylog}
	ctx,cancel:=context.WithTimeout(context.Background(),15*time.Second);defer cancel()
	conn,err:=tr1.Dial(ctx,&net.UDPAddr{IP:net.ParseIP("127.0.0.1"),Port:*port},tlsConf,&quic.Config{Tracer:qlog.DefaultConnectionTracer,MaxIdleTimeout:30*time.Second})
	if err!=nil{log.Fatal(err)}
	defer conn.CloseWithError(0,"migration probe complete")
	h3:=(&http3.Transport{}).NewClientConn(conn)
	handle:="quic-migration-0001"
	out:=[]record{}
	idA:="QBT-MIGRATION-TENANT-A-0001"
	bodyA,err:=request(ctx,h3,fmt.Sprintf("tenant-a.lab.test:%d",*port),idA);if err!=nil{log.Fatal(err)}
	if bodyA["tenant"]!="tenant-a" || bodyA["experiment_id"]!=idA{log.Fatalf("tenant A response mismatch: %#v",bodyA)}
	out=append(out,record{Type:"migration_request",ExperimentID:idA,Authority:fmt.Sprintf("tenant-a.lab.test:%d",*port),Tenant:"tenant-a",ConnectionHandle:handle,Protocol:"h3",LocalAddress:udp1.LocalAddr().String()})

	path,err:=conn.AddPath(tr2);if err!=nil{log.Fatal(err)}
	probeCtx,probeCancel:=context.WithTimeout(ctx,5*time.Second);defer probeCancel()
	if err=path.Probe(probeCtx);err!=nil{log.Fatalf("new path validation failed: %v",err)}
	if err=path.Switch();err!=nil{log.Fatalf("path switch failed: %v",err)}
	oldLocal,newLocal:=udp1.LocalAddr().String(),udp2.LocalAddr().String()
	out=append(out,record{Type:"path_migration",ConnectionHandle:handle,OldLocalAddress:oldLocal,NewLocalAddress:newLocal,PathValidated:true,PathSwitched:true})

	idB:="QBT-MIGRATION-TENANT-B-0001"
	bodyB,err:=request(ctx,h3,fmt.Sprintf("tenant-b.lab.test:%d",*port),idB);if err!=nil{log.Fatal(err)}
	if bodyB["tenant"]!="tenant-b" || bodyB["experiment_id"]!=idB{log.Fatalf("tenant B response mismatch: %#v",bodyB)}
	out=append(out,record{Type:"migration_request",ExperimentID:idB,Authority:fmt.Sprintf("tenant-b.lab.test:%d",*port),Tenant:"tenant-b",ConnectionHandle:handle,Protocol:"h3",LocalAddress:udp2.LocalAddr().String()})

	if err=os.MkdirAll("out",0700);err!=nil{log.Fatal(err)}
	f,err:=os.OpenFile(*output,os.O_CREATE|os.O_TRUNC|os.O_WRONLY,0600);if err!=nil{log.Fatal(err)};defer f.Close()
	for _,r:=range out{if err=json.NewEncoder(f).Encode(r);err!=nil{log.Fatal(err)}}
	fmt.Printf("validated QUIC path migration %s -> %s; tenant routing remained correct\n",oldLocal,newLocal)
}
