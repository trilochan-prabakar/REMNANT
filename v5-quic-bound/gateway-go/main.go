package main

import (
	"context"
	"crypto/tls"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"log"
	"net"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/quic-go/quic-go"
	"github.com/quic-go/quic-go/http3"
	"github.com/quic-go/quic-go/qlog"
)

type connKey struct{}
type connInfo struct{ ID string; Remote string; QUIC *quic.Conn }

type event struct {
	Time string `json:"time"`
	Type string `json:"type"`
	ExperimentID string `json:"experiment_id,omitempty"`
	ConnectionID string `json:"connection_instance_id,omitempty"`
	Authority string `json:"authority,omitempty"`
	ExpectedTenant string `json:"expected_tenant,omitempty"`
	SelectedTenant string `json:"selected_tenant,omitempty"`
	Upstream string `json:"upstream,omitempty"`
	RemoteAddr string `json:"remote_addr,omitempty"`
	Error string `json:"error,omitempty"`
}

type recorder struct { mu sync.Mutex; out *os.File }
func (r *recorder) emit(e event) {
	e.Time = time.Now().UTC().Format(time.RFC3339Nano)
	r.mu.Lock(); defer r.mu.Unlock()
	_ = json.NewEncoder(r.out).Encode(e)
}

func main() {
	addr := flag.String("listen", ":8443", "UDP HTTP/3 and TCP HTTP/2 listen address")
	cert := flag.String("cert", "certs/lab.pem", "TLS certificate")
	key := flag.String("key", "certs/lab-key.pem", "TLS private key")
	a := flag.String("tenant-a", "http://127.0.0.1:9001", "tenant A backend")
	b := flag.String("tenant-b", "http://127.0.0.1:9002", "tenant B backend")
	mode := flag.String("routing", "per-request-authority", "per-request-authority or connection-scoped-fault")
	logPath := flag.String("events", "out/gateway.jsonl", "append-only gateway event log")
	routeMapPath := flag.String("tenant-map", "", "optional JSON authority-to-tenant/upstream route map")
	flag.Parse()

	if *mode != "per-request-authority" && *mode != "connection-scoped-fault" { log.Fatal("invalid routing mode") }
	if err := os.MkdirAll("out", 0700); err != nil { log.Fatal(err) }
	f, err := os.OpenFile(*logPath, os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0600); if err != nil { log.Fatal(err) }
	defer f.Close()
	rec := &recorder{out:f}

	targetA, err := url.Parse(*a); if err != nil { log.Fatal(err) }
	targetB, err := url.Parse(*b); if err != nil { log.Fatal(err) }
	routes := map[string]tenantRoute{
 "tenant-a.lab.test": {Tenant:"tenant-a", Upstream:targetA.String()},
 "tenant-b.lab.test": {Tenant:"tenant-b", Upstream:targetB.String()},
}
if *routeMapPath!="" {
 data,err:=os.ReadFile(*routeMapPath); if err!=nil {log.Fatal(err)}
 routes,err=parseTenantRouteMap(data); if err!=nil {log.Fatal(err)}
}
routesByTenant:=make(map[string]*url.URL)
for _,route:=range routes { u,err:=url.Parse(route.Upstream); if err!=nil {log.Fatal(err)}; routesByTenant[route.Tenant]=u }
var connSeq atomic.Uint64
var firstTenant sync.Map

	handler := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/healthz" {
			w.WriteHeader(http.StatusNoContent)
			return
		}
		info, _ := r.Context().Value(connKey{}).(connInfo)
		remote := info.Remote
		if info.QUIC != nil { remote = info.QUIC.RemoteAddr().String() }
		id := r.Header.Get("X-Experiment-ID")
		if id == "" { id = r.URL.Query().Get("qb_id") }
		host := strings.ToLower(strings.Split(r.Host, ":")[0])
		route, knownAuthority := routes[host]
		expected := ""
		if knownAuthority { expected = route.Tenant }
		rec.emit(event{Type:"gateway_request_received", ExperimentID:id, ConnectionID:info.ID, Authority:r.Host, ExpectedTenant:expected, RemoteAddr:remote})
		if id == "" || expected == "" { http.Error(w, "missing experiment ID or unknown authority", http.StatusBadRequest); return }

		selected := expected
		if *mode == "connection-scoped-fault" {
			v, loaded := firstTenant.LoadOrStore(info.ID, expected)
			if loaded { selected, _ = v.(string) }
		}
		target, routed := routesByTenant[selected]
		if !routed { http.Error(w, "selected tenant has no configured upstream", http.StatusInternalServerError); return }
		upstream := target.String()
		rec.emit(event{Type:"gateway_route_selected", ExperimentID:id, ConnectionID:info.ID, Authority:r.Host, ExpectedTenant:expected, SelectedTenant:selected, Upstream:upstream, RemoteAddr:remote})

		proxy := &httputil.ReverseProxy{
			Rewrite: func(pr *httputil.ProxyRequest) {
				pr.SetURL(target)
				pr.Out.Header.Set("X-Experiment-ID", id)
				pr.Out.Header.Set("X-Expected-Tenant", expected)
			},
			ModifyResponse: func(resp *http.Response) error {
				resp.Header.Set("X-QB-Gateway-Route", selected)
				resp.Header.Set("Cache-Control", "no-store")
				resp.Header.Set("Access-Control-Allow-Origin", "*")
				resp.Header.Set("Access-Control-Allow-Methods", "GET, OPTIONS")
				return nil
			},
			ErrorHandler: func(w http.ResponseWriter, r *http.Request, e error) {
				rec.emit(event{Type:"gateway_upstream_error", ExperimentID:id, ConnectionID:info.ID, Error:e.Error()})
				http.Error(w, "upstream unavailable", http.StatusBadGateway)
			},
		}
		proxy.ServeHTTP(w,r)
	})

	// HTTP/3 and HTTP/2 deliberately share the numeric port on separate UDP/TCP
	// sockets. This makes protocol fallback a real negotiated transport control.
	tcpTLS := &tls.Config{MinVersion:tls.VersionTLS12, NextProtos:[]string{"h2", "http/1.1"}}
	tcpListener, err := net.Listen("tcp", *addr)
	if err != nil { log.Fatal(err) }
	tcpServer := &http.Server{
		Handler: handler,
		TLSConfig: tcpTLS,
		ConnContext: func(ctx context.Context, c net.Conn) context.Context {
			id := fmt.Sprintf("qb-tcp-%06d", connSeq.Add(1))
			rec.emit(event{Type:"gateway_connection_opened", ConnectionID:id, RemoteAddr:c.RemoteAddr().String()})
			return context.WithValue(ctx, connKey{}, connInfo{ID:id, Remote:c.RemoteAddr().String()})
		},
	}
	go func() {
		if err := tcpServer.ServeTLS(tcpListener, *cert, *key); err != nil && !errors.Is(err,http.ErrServerClosed) { log.Printf("TCP TLS listener: %v",err) }
	}()

	tlsConf := &tls.Config{MinVersion:tls.VersionTLS13, NextProtos:[]string{http3.NextProtoH3}}
	server := &http3.Server{
		Addr:*addr, TLSConfig:tlsConf, Handler:handler,
		QUICConfig:&quic.Config{MaxIdleTimeout:30*time.Second, KeepAlivePeriod:10*time.Second, Tracer:qlog.DefaultConnectionTracer},
		ConnContext:func(ctx context.Context, c *quic.Conn) context.Context {
			id := fmt.Sprintf("qb-conn-%06d", connSeq.Add(1))
			rec.emit(event{Type:"gateway_connection_opened", ConnectionID:id, RemoteAddr:c.RemoteAddr().String()})
			return context.WithValue(ctx, connKey{}, connInfo{ID:id, Remote:c.RemoteAddr().String(), QUIC:c})
		},
	}
	log.Printf("QUIC-BOUND HTTP/3 + HTTP/2 gateway listening on %s (routing=%s)", *addr, *mode)
	if err := server.ListenAndServeTLS(*cert,*key); err != nil && !errors.Is(err,http.ErrServerClosed) { log.Fatal(err) }
}
