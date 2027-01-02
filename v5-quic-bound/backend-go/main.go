package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"log"
	"net/http"
	"os"
	"sync"
	"time"
)

type record struct {
	Time string `json:"time"`
	Type string `json:"type"`
	ExperimentID string `json:"experiment_id"`
	Tenant string `json:"tenant"`
	Path string `json:"path"`
}

func main() {
	tenant := flag.String("tenant","tenant-a","immutable tenant identity")
	addr := flag.String("listen",":9001","listen address")
	logPath := flag.String("events","out/backend.jsonl","JSONL evidence log")
	flag.Parse()
	if *tenant!="tenant-a" && *tenant!="tenant-b" { log.Fatal("tenant must be tenant-a or tenant-b") }
	if err:=os.MkdirAll("out",0700); err!=nil { log.Fatal(err) }
	f,err:=os.OpenFile(*logPath,os.O_CREATE|os.O_APPEND|os.O_WRONLY,0600); if err!=nil { log.Fatal(err) }; defer f.Close()
	var mu sync.Mutex
	http.HandleFunc("/healthz",func(w http.ResponseWriter,r *http.Request){w.WriteHeader(http.StatusNoContent)})
	http.HandleFunc("/",func(w http.ResponseWriter,r *http.Request){
		id:=r.Header.Get("X-Experiment-ID")
		if id=="" { http.Error(w,"missing experiment ID",http.StatusBadRequest); return }
		ev:=record{Time:time.Now().UTC().Format(time.RFC3339Nano),Type:"backend_request_received",ExperimentID:id,Tenant:*tenant,Path:r.URL.Path}
		mu.Lock(); err:=json.NewEncoder(f).Encode(ev); mu.Unlock()
		if err!=nil { http.Error(w,"evidence write failed",http.StatusInternalServerError); return }
		w.Header().Set("Content-Type","application/json")
		w.Header().Set("Cache-Control","no-store")
		w.Header().Set("X-QB-Tenant",*tenant)
		_ = json.NewEncoder(w).Encode(map[string]string{"experiment_id":id,"tenant":*tenant,"path":r.URL.Path})
	})
	log.Printf("%s backend listening on %s",*tenant,*addr)
	log.Fatal(http.ListenAndServe(*addr,nil))
	_ = fmt.Sprintf("%s",*tenant)
}
