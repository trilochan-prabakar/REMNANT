package main

import (
 "context"
 "flag"
 "log"
 "net"
 "net/http"
 "os"
 "os/signal"
 "syscall"
 "time"
 "github.com/trilochan-prabakar/REMNANT/v4-research/origin-go/internal/origin"
)
func main(){
 data:=flag.String("data-listen","127.0.0.1:8088","data-plane address")
 control:=flag.String("control-listen","127.0.0.1:8089","private control-plane address")
 logPath:=flag.String("event-log","","optional append-only JSONL event log")
 token:=flag.String("control-token",os.Getenv("REMNANT_CONTROL_TOKEN"),"optional control token")
 flag.Parse()
 events,err:=origin.NewRecorder(*logPath);if err!=nil{log.Fatal(err)};defer events.Close()
 service:=origin.NewService(events)
 dl,err:=net.Listen("tcp",*data);if err!=nil{log.Fatal(err)}
 cl,err:=net.Listen("tcp",*control);if err!=nil{_ = dl.Close();log.Fatal(err)}
 ds:=&http.Server{Handler:service.DataHandler(),ReadHeaderTimeout:5*time.Second,IdleTimeout:60*time.Second}
 cs:=&http.Server{Handler:service.ControlHandler(*token),ReadHeaderTimeout:5*time.Second,IdleTimeout:30*time.Second}
 log.Printf("REMNANT V4 Research origin data=%s control=%s",dl.Addr(),cl.Addr())
 ctx,stop:=signal.NotifyContext(context.Background(),os.Interrupt,syscall.SIGTERM);defer stop()
 go func(){if e:=ds.Serve(dl);e!=nil&&e!=http.ErrServerClosed{log.Printf("data server: %v",e)}}()
 go func(){if e:=cs.Serve(cl);e!=nil&&e!=http.ErrServerClosed{log.Printf("control server: %v",e)}}()
 <-ctx.Done();shutdown,cancel:=context.WithTimeout(context.Background(),5*time.Second);defer cancel();_=ds.Shutdown(shutdown);_=cs.Shutdown(shutdown)
}
