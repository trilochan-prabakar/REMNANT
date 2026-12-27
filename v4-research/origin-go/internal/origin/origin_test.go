package origin

import (
 "io"
 "encoding/json"
 "net/http"
 "net/http/httptest"
 "strings"
 "testing"
 "time"
)
func fixture(t *testing.T)(*Service,*Recorder){t.Helper();r,e:=NewRecorder("");if e!=nil{t.Fatal(e)};return NewService(r),r}
func configure(t *testing.T,s *Service,c Config){t.Helper();e,err:=s.create(c);if err!=nil{t.Fatal(err)};_ = e}
func TestResponseAndCorrelation(t *testing.T){
 s,_:=fixture(t);configure(t,s,Config{ExperimentID:"e",TrialID:"t",ScenarioID:"E01",Body:"sample",Headers:map[string]string{"Cache-Control":"public"}})
 ts:=httptest.NewServer(s.DataHandler());defer ts.Close()
 resp,err:=http.Get(ts.URL+"/v1/response?experiment_id=e");if err!=nil{t.Fatal(err)};defer resp.Body.Close();b,_:=io.ReadAll(resp.Body)
 if string(b)!="sample"||resp.Header.Get("X-Remnant-Origin-Scenario")!="E01"||resp.Header.Get("Cache-Control")!="public"{t.Fatalf("unexpected response: %q %#v",b,resp.Header)}
}
func TestRecipientSpecificBodyVariant(t *testing.T) {
 s,_:=fixture(t)
 configure(t,s,Config{ExperimentID:"variant",TrialID:"t",ScenarioID:"E10",Chunks:[]string{"default"},
  BodyVariantsByHeader:map[string]map[string]string{"X-Remnant-Context-Tenant":{"tenant-a":"canary-a","tenant-b":"canary-b"}}})
 ts:=httptest.NewServer(s.DataHandler());defer ts.Close()
 for tenant,want:=range map[string]string{"tenant-a":"canary-a","tenant-b":"canary-b"} {
  req,_:=http.NewRequest("GET",ts.URL+"/v1/response?experiment_id=variant",nil)
  req.Header.Set("X-Remnant-Context-Tenant",tenant)
  resp,err:=http.DefaultClient.Do(req);if err!=nil{t.Fatal(err)}
  body,_:=io.ReadAll(resp.Body);resp.Body.Close()
  if string(body)!=want{t.Fatalf("tenant %s got %q, want %q",tenant,body,want)}
 }
}

func TestRecipientSpecificChunkVariantsPreserveProgressiveBoundaries(t *testing.T) {
 s,events:=fixture(t)
 configure(t,s,Config{
  ExperimentID:"chunk-variants",TrialID:"t",ScenarioID:"E10",
  Chunks:[]string{"default-1","default-2","default-3"},
  ChunkVariantsByHeader:map[string]map[string][]string{
   "X-Remnant-Context-Tenant":{
    "tenant-a":{"tenant-a-1","tenant-a-2","tenant-a-3"},
    "tenant-b":{"tenant-b-1","tenant-b-2","tenant-b-3"},
   },
  },
 })
 ts:=httptest.NewServer(s.DataHandler());defer ts.Close()
 for tenant,want:=range map[string]string{
  "tenant-a":"tenant-a-1tenant-a-2tenant-a-3",
  "tenant-b":"tenant-b-1tenant-b-2tenant-b-3",
 }{
  req,_:=http.NewRequest("GET",ts.URL+"/v1/response?experiment_id=chunk-variants",nil)
  req.Header.Set("X-Remnant-Context-Tenant",tenant)
  resp,err:=http.DefaultClient.Do(req);if err!=nil{t.Fatal(err)}
  body,_:=io.ReadAll(resp.Body);resp.Body.Close()
  if string(body)!=want{t.Fatalf("tenant %s got %q, want %q",tenant,body,want)}
 }
 chunksSent:=0
 for _,event:=range events.Snapshot(0,100){if event.EventType=="origin_chunk_sent"{chunksSent++}}
 if chunksSent!=6{t.Fatalf("got %d chunk events, want 6 (three chunks per tenant)",chunksSent)}
}

func TestChunkVariantLengthMustMatchConfiguredChunks(t *testing.T) {
 s,_:=fixture(t)
 _,err:=s.create(Config{
  ExperimentID:"bad-chunks",TrialID:"t",ScenarioID:"E10",
  Chunks:[]string{"one","two"},
  ChunkVariantsByHeader:map[string]map[string][]string{
   "X-Remnant-Context-Tenant":{"tenant-a":{"only-one"}},
  },
 })
 if err==nil{t.Fatal("expected mismatched chunk variant to be rejected")}
}

func TestChunkVariantBodySizeLimit(t *testing.T) {
 s,_:=fixture(t)
 _,err:=s.create(Config{
  ExperimentID:"oversized-chunks",TrialID:"t",ScenarioID:"E10",
  Chunks:[]string{"default"},
  ChunkVariantsByHeader:map[string]map[string][]string{
   "X-Remnant-Context-Tenant":{"tenant-a":{strings.Repeat("x",(4<<20)+1)}},
  },
 })
 if err==nil{t.Fatal("expected oversized chunk variant to be rejected")}
}

func TestHeaderGateAndSharedChunkBarrier(t *testing.T){
 s,events:=fixture(t);e:=configureAndReturn(t,s,Config{ExperimentID:"e",TrialID:"t",ScenarioID:"T2",Chunks:[]string{"one","two"},HoldHeaders:true,GateAfterFirstChunk:true})
 ts:=httptest.NewServer(s.DataHandler());defer ts.Close()
 done:=make(chan string,1);go func(){resp,err:=http.Get(ts.URL+"/v1/response?experiment_id=e");if err!=nil{done<-err.Error();return};defer resp.Body.Close();b,_:=io.ReadAll(resp.Body);done<-string(b)}()
 waitEvent(t,events,"origin_request_received");e.releaseHeaders()
 deadline:=time.Now().Add(time.Second);for time.Now().Before(deadline){found:=false;for _,v:=range events.Snapshot(0,100){if v.EventType=="origin_chunk_sent"{found=true}};if found{break};time.Sleep(time.Millisecond)}
 e.releaseChunk()
 select{case got:=<-done:if got!="onetwo"{t.Fatalf("got %q",got)};case<-time.After(time.Second):t.Fatal("request did not complete")}
}
func configureAndReturn(t *testing.T,s *Service,c Config)*Experiment{t.Helper();if c.Status==0{c.Status=200};if c.Chunks==nil{c.Chunks=[]string{c.Body}};e,err:=s.create(c);if err!=nil{t.Fatal(err)};return e}
func TestValidationRejectsTransportHeadersAndCRLF(t *testing.T){
 s,_:=fixture(t)
 for _,c:=range []Config{{ExperimentID:"e",TrialID:"t",ScenarioID:"s",Headers:map[string]string{"Content-Length":"2"}},{ExperimentID:"e",TrialID:"t",ScenarioID:"s",Headers:map[string]string{"X-Test":"ok\r\nInjected: yes"}},{ExperimentID:"e",TrialID:"t",ScenarioID:"s",Headers:map[string]string{"Bad(Name":"value"}}}{
  if _,err:=s.create(c);err==nil{t.Fatal("expected validation failure")}
 }
}
func TestControlTokenAndUnknownExperiment(t *testing.T){
 s,_:=fixture(t);ts:=httptest.NewServer(s.ControlHandler("secret"));defer ts.Close()
 resp,err:=http.Get(ts.URL+"/healthz");if err!=nil{t.Fatal(err)};resp.Body.Close();if resp.StatusCode!=401{t.Fatalf("got %d",resp.StatusCode)}
 ts2:=httptest.NewServer(s.DataHandler());defer ts2.Close();resp,err=http.Get(ts2.URL+"/v1/response?experiment_id=missing");if err!=nil{t.Fatal(err)};resp.Body.Close();if resp.StatusCode!=404{t.Fatalf("got %d",resp.StatusCode)}
}
func TestEventsNeverIncludeCredentialsOrBodies(t *testing.T){
 s,events:=fixture(t);configure(t,s,Config{ExperimentID:"e",TrialID:"t",ScenarioID:"E01",Body:"secret-response"})
 ts:=httptest.NewServer(s.DataHandler());defer ts.Close();req,_:=http.NewRequest("GET",ts.URL+"/v1/response?experiment_id=e",nil);req.Header.Set("Authorization","Bearer secret-token");req.Header.Set("Cookie","sid=secret")
 resp,err:=http.DefaultClient.Do(req);if err!=nil{t.Fatal(err)};io.Copy(io.Discard,resp.Body);resp.Body.Close()
 for _,ev:=range events.Snapshot(0,100){raw,_:=json.Marshal(ev);if strings.Contains(string(raw),"secret-token")||strings.Contains(string(raw),"sid=secret")||strings.Contains(string(raw),"secret-response"){t.Fatal("sensitive data leaked into event")}}
}

func waitEvent(t *testing.T,r *Recorder,typ string){t.Helper();deadline:=time.Now().Add(time.Second);for time.Now().Before(deadline){for _,e:=range r.Snapshot(0,100){if e.EventType==typ{return}};time.Sleep(time.Millisecond)};t.Fatalf("event %s not observed",typ)}

func TestOriginEventsDoNotClaimProxyAttachment(t *testing.T) {
 s,events:=fixture(t)
 configure(t,s,Config{ExperimentID:"e",TrialID:"t",ScenarioID:"E01",Body:"sample"})
 ts:=httptest.NewServer(s.DataHandler());defer ts.Close()
 resp,err:=http.Get(ts.URL+"/v1/response?experiment_id=e");if err!=nil{t.Fatal(err)}
 io.Copy(io.Discard,resp.Body);resp.Body.Close()
 found:=false
 for _,ev:=range events.Snapshot(0,100){
  if ev.EventType=="origin_request_received"{
   found=true
   if ev.Evidence.Grade!="U"{t.Fatalf("origin event attachment grade = %q, want U",ev.Evidence.Grade)}
   if ev.Evidence.Source!="origin-go-origin-observation-no-proxy-attachment-visibility"{t.Fatalf("unexpected evidence source: %q",ev.Evidence.Source)}
  }
 }
 if !found{t.Fatal("origin_request_received event not observed")}
}
