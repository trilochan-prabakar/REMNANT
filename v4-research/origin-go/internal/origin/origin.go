package origin

import (
 "crypto/rand"
 "crypto/subtle"
 "crypto/sha256"
 "encoding/hex"
 "encoding/json"
 "errors"
 "fmt"
 "io"
 "net/http"
 "net/url"
 "os"
 "path/filepath"
 "strconv"
 "strings"
 "sync"
 "time"
)

type Config struct {
 ExperimentID string `json:"experiment_id"`
 TrialID string `json:"trial_id"`
 ScenarioID string `json:"scenario_id"`
 Status int `json:"status"`
 Headers map[string]string `json:"headers"`
 Body string `json:"body,omitempty"`
 Chunks []string `json:"chunks,omitempty"`
 BodyVariantsByHeader map[string]map[string]string `json:"body_variants_by_header,omitempty"`
 ChunkVariantsByHeader map[string]map[string][]string `json:"chunk_variants_by_header,omitempty"`
 HoldHeaders bool `json:"hold_headers"`
 HoldBody bool `json:"hold_body"`
 GateAfterFirstChunk bool `json:"gate_after_first_chunk"`
}
type Evidence struct { Grade string `json:"grade"`; Source string `json:"source"`; CorrelationKeys []string `json:"correlation_keys,omitempty"` }
type Event struct {
 SchemaVersion string `json:"schema_version"`; EventID string `json:"event_id"`
 ExperimentID string `json:"experiment_id"`; TrialID string `json:"trial_id"`; ScenarioID string `json:"scenario_id"`
 Component string `json:"component"`; EventType string `json:"event_type"`; Sequence uint64 `json:"sequence"`
 OccurredAtUTC time.Time `json:"occurred_at_utc"`; MonotonicNS int64 `json:"monotonic_ns"`; ClockDomain string `json:"clock_domain"`
 RequestID *string `json:"request_id"`; RecipientID *string `json:"recipient_id"`; FlightID *string `json:"flight_id"`; ProxyID *string `json:"proxy_id"`
 Evidence Evidence `json:"evidence"`; Payload map[string]any `json:"payload"`
}
type Recorder struct { mu sync.Mutex; start time.Time; seq uint64; events []Event; file *os.File }
func NewRecorder(path string)(*Recorder,error){r:=&Recorder{start:time.Now()};if path!=""{if err:=os.MkdirAll(filepath.Dir(path),0700);err!=nil{return nil,err};f,e:=os.OpenFile(path,os.O_CREATE|os.O_APPEND|os.O_WRONLY,0600);if e!=nil{return nil,e};r.file=f};return r,nil}
func(r *Recorder)Close()error{r.mu.Lock();defer r.mu.Unlock();if r.file!=nil{return r.file.Close()};return nil}
func(r *Recorder)Emit(c Config,typ,req,recipient string,payload map[string]any) Event{
 now:=time.Now().UTC()
 e:=Event{SchemaVersion:"1.0.0",EventID:uuid(),ExperimentID:c.ExperimentID,TrialID:c.TrialID,ScenarioID:c.ScenarioID,Component:"origin-go",EventType:typ,OccurredAtUTC:now,ClockDomain:"origin-go-process",RequestID:ptr(req),RecipientID:ptr(recipient),Evidence:Evidence{Grade:"U",Source:"origin-go-origin-observation-no-proxy-attachment-visibility"}}
 if e.Payload==nil{e.Payload=map[string]any{}}
 for k,v:=range payload{e.Payload[k]=v}
 r.mu.Lock();defer r.mu.Unlock();r.seq++;e.Sequence=r.seq;e.MonotonicNS=time.Since(r.start).Nanoseconds()
 if len(r.events)>=10000{r.events=append(r.events[:0],r.events[1:]...)};r.events=append(r.events,e)
 if r.file!=nil{if raw,err:=json.Marshal(e);err==nil{_,_=r.file.Write(append(raw,'\n'))}}
 return e
}
func(r *Recorder)Snapshot(after uint64,limit int)[]Event{r.mu.Lock();defer r.mu.Unlock();if limit<1||limit>5000{limit=1000};out:=[]Event{};for _,e:=range r.events{if e.Sequence>after{out=append(out,e);if len(out)>=limit{break}}};return out}
func ptr(s string)*string{if s==""{return nil};return &s}
func uuid()string{b:=make([]byte,16);_,_=rand.Read(b);b[6]=(b[6]&0x0f)|0x40;b[8]=(b[8]&0x3f)|0x80;h:=hex.EncodeToString(b);return h[:8]+"-"+h[8:12]+"-"+h[12:16]+"-"+h[16:20]+"-"+h[20:]}

type Experiment struct {
 C Config
 mu sync.Mutex
 headers chan struct{}
 body chan struct{}
 changed chan struct{}
 aborted chan struct{}
 headerReleased,bodyReleased bool
 chunksReleased int
 abortOnce sync.Once
}
func newExperiment(c Config)*Experiment{return &Experiment{C:c,headers:make(chan struct{}),body:make(chan struct{}),changed:make(chan struct{}),aborted:make(chan struct{})}}
func(e *Experiment)releaseHeaders()bool{e.mu.Lock();defer e.mu.Unlock();if e.headerReleased{return false};e.headerReleased=true;close(e.headers);return true}
func(e *Experiment)releaseBody()bool{e.mu.Lock();defer e.mu.Unlock();if e.bodyReleased{return false};e.bodyReleased=true;close(e.body);return true}
func(e *Experiment)releaseChunk()int{e.mu.Lock();defer e.mu.Unlock();e.chunksReleased++;close(e.changed);e.changed=make(chan struct{});return e.chunksReleased}
func(e *Experiment)abort(){e.abortOnce.Do(func(){close(e.aborted)})}
func(e *Experiment)wait(ch <-chan struct{},ctx <-chan struct{})error{select{case<-ch:return nil;case<-e.aborted:return errors.New("experiment aborted");case<-ctx:return errors.New("request cancelled")}}
func(e *Experiment)waitChunk(n int,ctx <-chan struct{})error{for{e.mu.Lock();if e.chunksReleased>=n{e.mu.Unlock();return nil};ch:=e.changed;e.mu.Unlock();select{case<-ch:case<-e.aborted:return errors.New("experiment aborted");case<-ctx:return errors.New("request cancelled")}}}
func(e *Experiment)state()map[string]any{e.mu.Lock();defer e.mu.Unlock();return map[string]any{"experiment_id":e.C.ExperimentID,"trial_id":e.C.TrialID,"scenario_id":e.C.ScenarioID,"headers_released":e.headerReleased||!e.C.HoldHeaders,"body_released":e.bodyReleased||!e.C.HoldBody,"released_chunks":e.chunksReleased,"aborted":closed(e.aborted)}}
func closed(ch <-chan struct{})bool{select{case<-ch:return true;default:return false}}

type AuthenticatedIdentity struct {
 Principal string `json:"principal"`
 Tenant string `json:"tenant"`
 Plan string `json:"plan"`
 Token string `json:"token"`
}
type IdentityRegistration struct {
 ExperimentID string `json:"experiment_id"`
 Credentials map[string]AuthenticatedIdentity `json:"credentials"`
}
type Service struct {
 mu sync.RWMutex
 experiments map[string]*Experiment
 identities map[string]map[string]AuthenticatedIdentity
 events *Recorder
}
func NewService(events *Recorder)*Service{return &Service{experiments:map[string]*Experiment{},identities:map[string]map[string]AuthenticatedIdentity{},events:events}}
func(s *Service)create(c Config)(*Experiment,error){
 if !safeID(c.ExperimentID)||!safeID(c.TrialID)||!safeID(c.ScenarioID){return nil,errors.New("IDs must be 1-128 safe characters")}
 if c.Status==0{c.Status=200};if c.Status<200||c.Status>599{return nil,errors.New("status must be 200-599")}
 if len(c.Headers)>64{return nil,errors.New("maximum 64 response headers")}
 for k,v:=range c.Headers{if !validHeaderName(k)||hop(k)||strings.EqualFold(k,"Content-Length")||strings.EqualFold(k,"Transfer-Encoding"){return nil,fmt.Errorf("invalid or transport-owned header %q",k)};if !validHeaderValue(v){return nil,fmt.Errorf("invalid header value %q",k)}}
 if len(c.Chunks)==0{c.Chunks=[]string{c.Body}}else if c.Body!=""{return nil,errors.New("provide body or chunks, not both")}
 if len(c.Chunks)>128{return nil,errors.New("maximum 128 chunks")}
 if len(c.BodyVariantsByHeader)>0 && len(c.ChunkVariantsByHeader)>0{return nil,errors.New("provide body variants or chunk variants, not both")}
 if len(c.ChunkVariantsByHeader)>64{return nil,errors.New("maximum 64 chunk variant headers")}
 for header,variants:=range c.ChunkVariantsByHeader{
  if !validHeaderName(header)||len(variants)==0{return nil,fmt.Errorf("invalid chunk variant header %q",header)}
  for value,chunks:=range variants{
   if value==""||len(chunks)!=len(c.Chunks){return nil,fmt.Errorf("chunk variant for %s=%q must provide exactly %d chunks",header,value,len(c.Chunks))}
   variantSize:=0
   for _,chunk:=range chunks{
    if chunk==""{return nil,fmt.Errorf("chunk variant for %s=%q contains an empty chunk",header,value)}
    variantSize+=len(chunk)
   }
   if variantSize>4<<20{return nil,fmt.Errorf("chunk variant for %s=%q exceeds 4 MiB",header,value)}
  }
 }
 size:=0;for _,v:=range c.Chunks{size+=len(v)};if size>4<<20{return nil,errors.New("body exceeds 4 MiB")}
 s.mu.Lock();defer s.mu.Unlock();if _,ok:=s.experiments[c.ExperimentID];ok{return nil,errors.New("experiment already exists")}
 e:=newExperiment(c);s.experiments[c.ExperimentID]=e;return e,nil
}
func(s *Service)get(id string)(*Experiment,bool){s.mu.RLock();defer s.mu.RUnlock();e,ok:=s.experiments[id];return e,ok}
func(s *Service)remove(id string){s.mu.Lock();defer s.mu.Unlock();if e:=s.experiments[id];e!=nil{e.abort();delete(s.experiments,id);delete(s.identities,id)}}

func(s *Service)registerIdentities(w http.ResponseWriter,r *http.Request){
 if r.Method!="POST"{method(w);return}
 r.Body=http.MaxBytesReader(w,r.Body,1<<20)
 var registration IdentityRegistration
 d:=json.NewDecoder(r.Body);d.DisallowUnknownFields()
 if err:=d.Decode(&registration);err!=nil{jsonOut(w,400,map[string]string{"error":"invalid identity registration"});return}
 var extra any;if err:=d.Decode(&extra);err!=io.EOF{jsonOut(w,400,map[string]string{"error":"expected one JSON value"});return}
 if !safeID(registration.ExperimentID)||len(registration.Credentials)==0||len(registration.Credentials)>64{jsonOut(w,400,map[string]string{"error":"invalid experiment ID or credential mapping count"});return}
 seenTokens:=map[string]bool{}
 for profile,identity:=range registration.Credentials{
  if !safeID(profile)||!safeID(identity.Principal)||!safeID(identity.Tenant)||!safeID(identity.Plan)||!safeID(identity.Token)||len(identity.Token)<16{
   jsonOut(w,400,map[string]string{"error":"credential profiles, opaque tokens and identity labels must be safe synthetic values"});return
  }
  if seenTokens[identity.Token]{jsonOut(w,400,map[string]string{"error":"duplicate synthetic credential token"});return}
  seenTokens[identity.Token]=true
 }
 s.mu.Lock()
 defer s.mu.Unlock()
 if _,exists:=s.identities[registration.ExperimentID];exists{
  jsonOut(w,409,map[string]string{"error":"identity mapping already registered"});return
 }
 cloned:=make(map[string]AuthenticatedIdentity,len(registration.Credentials))
 for profile,identity:=range registration.Credentials{cloned[profile]=identity}
 s.identities[registration.ExperimentID]=cloned
 jsonOut(w,201,map[string]any{"registered":true,"experiment_id":registration.ExperimentID,"credential_profiles":len(cloned)})
}
func(s *Service)authenticate(w http.ResponseWriter,r *http.Request){
 if r.Method!="GET"&&r.Method!="POST"{method(w);return}
 // auth_request accepts only a URI, not a URI plus a separately parsed args
 // vector. Nginx therefore forwards the original request URI in a header.
 // Read the experiment scope only from that gateway-supplied header.
 originalURI:=r.Header.Get("X-Remnant-Original-URI")
 parsed,err:=url.ParseRequestURI(originalURI)
 if err!=nil||parsed.IsAbs()||parsed.Host!=""||parsed.Fragment!=""{
  s.recordAuthDecision("",false,"invalid_original_uri")
  jsonOut(w,http.StatusUnauthorized,map[string]string{"error":"unauthorized"});return
 }
 experimentID:=parsed.Query().Get("experiment_id")
 if !safeID(experimentID){
  s.recordAuthDecision(experimentID,false,"invalid_experiment_scope")
  jsonOut(w,http.StatusUnauthorized,map[string]string{"error":"unauthorized"});return
 }
 raw:=r.Header.Get("Authorization")
 const prefix="Bearer "
 if !strings.HasPrefix(raw,prefix){s.recordAuthDecision(experimentID,false,"missing_or_malformed_bearer");jsonOut(w,401,map[string]string{"error":"unauthorized"});return}
 supplied:=strings.TrimPrefix(raw,prefix)
 if supplied==""||len(supplied)>128{s.recordAuthDecision(experimentID,false,"invalid_bearer_length");jsonOut(w,401,map[string]string{"error":"unauthorized"});return}
 suppliedDigest:=sha256.Sum256([]byte(supplied))
 s.mu.RLock();identities:=s.identities[experimentID];var identity AuthenticatedIdentity;matched:=0
 for _,candidate:=range identities{candidateDigest:=sha256.Sum256([]byte(candidate.Token));equal:=subtle.ConstantTimeCompare(suppliedDigest[:],candidateDigest[:]);matched|=equal;if equal==1{identity=candidate}}
 s.mu.RUnlock()
 if matched!=1{s.recordAuthDecision(experimentID,false,"credential_not_recognized");jsonOut(w,401,map[string]string{"error":"unauthorized"});return}
 s.recordAuthDecision(experimentID,true,"authenticated")
 w.Header().Set("X-Remnant-Authenticated-Principal",identity.Principal)
 w.Header().Set("X-Remnant-Authenticated-Tenant",identity.Tenant)
 w.Header().Set("X-Remnant-Authenticated-Plan",identity.Plan)
 w.WriteHeader(http.StatusNoContent)
}
func(s *Service)recordAuthDecision(experimentID string,allowed bool,reason string){
 s.mu.RLock();e:=s.experiments[experimentID];s.mu.RUnlock()
 if e==nil||s.events==nil{return}
 decision:="rejected";if allowed{decision="authenticated"}
 s.events.Emit(e.C,"identity_authentication_decision","","",map[string]any{"decision":decision,"reason":reason})
}
func(s *Service)DataHandler()http.Handler{
 m:=http.NewServeMux()
 m.HandleFunc("/healthz",func(w http.ResponseWriter,r *http.Request){jsonOut(w,200,map[string]any{"status":"ok","component":"origin-go"})})
 m.HandleFunc("/v1/response",s.response)
 m.HandleFunc("/v1/auth",s.authenticate)
 return m
}
func(s *Service)response(w http.ResponseWriter,r *http.Request){
 if r.Method!="GET"&&r.Method!="HEAD"{http.Error(w,"method not allowed",405);return}
 e,ok:=s.get(r.URL.Query().Get("experiment_id"));if !ok{http.Error(w,"unknown experiment",404);return}
 req:=newID();recipient:=safeLabel(r.Header.Get("X-Remnant-Recipient"),64);runnerRequestID:=safeLabel(r.Header.Get("X-Remnant-Request-ID"),64)
 s.events.Emit(e.C,"origin_request_received",req,recipient,map[string]any{"method":r.Method,"runner_request_id":runnerRequestID,"context_principal":r.Header.Get("X-Remnant-Context-Principal"),"context_tenant":r.Header.Get("X-Remnant-Context-Tenant"),"context_plan":r.Header.Get("X-Remnant-Context-Plan"),"authorization_forwarded":r.Header.Get("Authorization")!=""})
 if e.C.HoldHeaders{if err:=e.wait(e.headers,r.Context().Done());err!=nil{s.events.Emit(e.C,"origin_request_cancelled",req,recipient,map[string]any{"stage":"headers"});if r.Context().Err()==nil{http.Error(w,"experiment aborted",http.StatusServiceUnavailable)};return}}
 for k,v:=range e.C.Headers{w.Header().Set(k,v)}
 chunks:=e.C.Chunks
 for header,variants:=range e.C.ChunkVariantsByHeader{if selected,ok:=variants[r.Header.Get(header)];ok{chunks=selected;break}}
 for header,variants:=range e.C.BodyVariantsByHeader{if body,ok:=variants[r.Header.Get(header)];ok{chunks=[]string{body};break}}
 total:=0;for _,v:=range chunks{total+=len(v)}
 w.Header().Set("Content-Length",strconv.Itoa(total));w.Header().Set("X-Remnant-Origin-Request",req);w.Header().Set("X-Remnant-Origin-Scenario",e.C.ScenarioID);w.WriteHeader(e.C.Status)
 if r.Method=="HEAD"{s.events.Emit(e.C,"origin_headers_sent",req,recipient,map[string]any{"status":e.C.Status,"head":true});return}
 s.events.Emit(e.C,"origin_headers_sent",req,recipient,map[string]any{"status":e.C.Status,"content_length":total})
 if f,ok:=w.(http.Flusher);ok{f.Flush();s.events.Emit(e.C,"origin_headers_flushed",req,recipient,map[string]any{"status":e.C.Status})}
 if e.C.HoldBody{if err:=e.wait(e.body,r.Context().Done());err!=nil{s.events.Emit(e.C,"origin_request_cancelled",req,recipient,map[string]any{"stage":"body"});return}}
 for i,chunk:=range chunks{if i>0&&e.C.GateAfterFirstChunk{if err:=e.waitChunk(i,r.Context().Done());err!=nil{s.events.Emit(e.C,"origin_request_cancelled",req,recipient,map[string]any{"stage":"chunk","chunk_index":i});return}};n,err:=io.WriteString(w,chunk);if err!=nil{s.events.Emit(e.C,"origin_write_failed",req,recipient,map[string]any{"chunk_index":i,"bytes_written":n});return};if f,ok:=w.(http.Flusher);ok{f.Flush()};sum:=sha256.Sum256([]byte(chunk));s.events.Emit(e.C,"origin_chunk_sent",req,recipient,map[string]any{"chunk_index":i,"bytes":n,"chunk_sha256":hex.EncodeToString(sum[:])})}
 s.events.Emit(e.C,"origin_body_completed",req,recipient,map[string]any{"chunks":len(chunks),"bytes":total})
}
func(s *Service)ControlHandler(token string)http.Handler{
 m:=http.NewServeMux()
 m.HandleFunc("/healthz",func(w http.ResponseWriter,r *http.Request){jsonOut(w,200,map[string]any{"status":"ok","component":"origin-go-control"})})
 m.HandleFunc("/v1/control/identities",s.registerIdentities)
 m.HandleFunc("/v1/control/experiments",func(w http.ResponseWriter,r *http.Request){
  if r.Method!="POST"{method(w);return};r.Body=http.MaxBytesReader(w,r.Body,1<<20);var c Config;d:=json.NewDecoder(r.Body);d.DisallowUnknownFields();if err:=d.Decode(&c);err!=nil{jsonOut(w,400,map[string]string{"error":"invalid JSON: "+err.Error()});return};var extra any;if err:=d.Decode(&extra);err!=io.EOF{jsonOut(w,400,map[string]string{"error":"expected one JSON value"});return};e,err:=s.create(c);if err!=nil{status:=400;if err.Error()=="experiment already exists"{status=409};jsonOut(w,status,map[string]string{"error":err.Error()});return};s.events.Emit(e.C,"experiment_configured","","",map[string]any{"status":e.C.Status,"chunk_count":len(e.C.Chunks),"hold_headers":e.C.HoldHeaders,"hold_body":e.C.HoldBody,"gate_after_first_chunk":e.C.GateAfterFirstChunk});jsonOut(w,201,e.state())
 })
 m.HandleFunc("/v1/control/experiments/",func(w http.ResponseWriter,r *http.Request){s.controlExperiment(w,r)})
 m.HandleFunc("/v1/control/events",func(w http.ResponseWriter,r *http.Request){if r.Method!="GET"{method(w);return};after,_:=strconv.ParseUint(r.URL.Query().Get("after"),10,64);limit,_:=strconv.Atoi(r.URL.Query().Get("limit"));jsonOut(w,200,map[string]any{"events":s.events.Snapshot(after,limit)})})
 return http.HandlerFunc(func(w http.ResponseWriter,r *http.Request){if token!=""&&r.Header.Get("X-Remnant-Control-Token")!=token{jsonOut(w,401,map[string]string{"error":"unauthorized"});return};m.ServeHTTP(w,r)})
}
func(s *Service)controlExperiment(w http.ResponseWriter,r *http.Request){
 p:=strings.Split(strings.Trim(strings.TrimPrefix(r.URL.Path,"/v1/control/experiments/"),"/"),"/")
 if len(p)!=2||!safeID(p[0]){http.NotFound(w,r);return};e,ok:=s.get(p[0]);if !ok{jsonOut(w,404,map[string]string{"error":"unknown experiment"});return}
 switch p[1]{case "state":if r.Method!="GET"{method(w);return};jsonOut(w,200,e.state());case "release-headers":if r.Method!="POST"{method(w);return};v:=e.releaseHeaders();s.events.Emit(e.C,"headers_gate_released","","",map[string]any{"changed":v});jsonOut(w,200,map[string]any{"released":true,"changed":v});case "release-body":if r.Method!="POST"{method(w);return};v:=e.releaseBody();s.events.Emit(e.C,"body_gate_released","","",map[string]any{"changed":v});jsonOut(w,200,map[string]any{"released":true,"changed":v});case "release-chunk":if r.Method!="POST"{method(w);return};n:=e.releaseChunk();s.events.Emit(e.C,"chunk_gate_released","","",map[string]any{"released_chunks":n});jsonOut(w,200,map[string]any{"released_chunks":n});case "abort":if r.Method!="POST"{method(w);return};e.abort();s.events.Emit(e.C,"experiment_aborted","","",nil);jsonOut(w,200,map[string]any{"aborted":true});case "delete":if r.Method!="DELETE"{method(w);return};s.remove(p[0]);w.WriteHeader(204);default:jsonOut(w,404,map[string]string{"error":"unknown action"})}
}
func safeID(v string)bool{if len(v)<1||len(v)>128{return false};for _,r:=range v{if !(r>='a'&&r<='z'||r>='A'&&r<='Z'||r>='0'&&r<='9'||strings.ContainsRune("._:-",r)){return false}};return true}
func safeLabel(v string,n int)string{if len(v)>n{return ""};if v!=""&&!safeID(v){return ""};return v}
func hop(k string)bool{switch strings.ToLower(k){case "connection","keep-alive","proxy-authenticate","proxy-authorization","te","trailer","upgrade":return true};return false}
func newID()string{b:=make([]byte,16);if _,e:=rand.Read(b);e!=nil{return strconv.FormatInt(time.Now().UnixNano(),16)};return hex.EncodeToString(b)}
func jsonOut(w http.ResponseWriter,status int,v any){w.Header().Set("Content-Type","application/json");w.Header().Set("Cache-Control","no-store");w.Header().Set("X-Content-Type-Options","nosniff");w.WriteHeader(status);_=json.NewEncoder(w).Encode(v)}
func method(w http.ResponseWriter){jsonOut(w,405,map[string]string{"error":"method not allowed"})}
func validHeaderName(v string)bool{if v==""{return false};for _,r:=range v{if !(r>='a'&&r<='z'||r>='A'&&r<='Z'||r>='0'&&r<='9'||strings.ContainsRune("!#$%&'*+-.^_`|~",r)){return false}};return true}
func validHeaderValue(v string)bool{for _,r:=range v{if r<0x20&&r!='\t'||r==0x7f{return false}};return true}
