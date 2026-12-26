package origin

import (
 "encoding/json"
 "io"
 "net/http"
 "net/http/httptest"
 "strings"
 "testing"
)

func TestTrustedIdentityRegistrationAndAuthentication(t *testing.T) {
 s,_:=fixture(t)
 control:=httptest.NewServer(s.ControlHandler("test-control-token"));defer control.Close()
 registration:=IdentityRegistration{
  ExperimentID:"identity-exp",
  Credentials:map[string]AuthenticatedIdentity{
   "credential-a":{Principal:"principal-a",Tenant:"tenant-a",Plan:"basic",Token:"opaque-synthetic-token-a-0001"},
   "credential-b":{Principal:"principal-b",Tenant:"tenant-b",Plan:"premium",Token:"opaque-synthetic-token-b-0002"},
  },
 }
 raw,_:=json.Marshal(registration)
 req,_:=http.NewRequest(http.MethodPost,control.URL+"/v1/control/identities",strings.NewReader(string(raw)))
 req.Header.Set("X-Remnant-Control-Token","test-control-token")
 resp,err:=http.DefaultClient.Do(req);if err!=nil{t.Fatal(err)};resp.Body.Close()
 if resp.StatusCode!=http.StatusCreated{t.Fatalf("registration status=%d",resp.StatusCode)}
 configure(t,s,Config{ExperimentID:"identity-exp",TrialID:"identity-trial",ScenarioID:"I03",Body:"synthetic"})
 data:=httptest.NewServer(s.DataHandler());defer data.Close()
 auth,_:=http.NewRequest(http.MethodGet,data.URL+"/v1/auth",nil)
 auth.Header.Set("X-Remnant-Original-URI","/v1/response?experiment_id=identity-exp")
 auth.Header.Set("Authorization","Bearer opaque-synthetic-token-b-0002")
 got,err:=http.DefaultClient.Do(auth);if err!=nil{t.Fatal(err)};got.Body.Close()
 if got.StatusCode!=http.StatusNoContent{t.Fatalf("auth status=%d",got.StatusCode)}
 if got.Header.Get("X-Remnant-Authenticated-Tenant")!="tenant-b"||
  got.Header.Get("X-Remnant-Authenticated-Principal")!="principal-b"||
  got.Header.Get("X-Remnant-Authenticated-Plan")!="premium"{
  t.Fatalf("unexpected canonical identity headers: %#v",got.Header)
 }
}

func TestTrustedIdentityRejectsInvalidCredentialAndUnknownExperiment(t *testing.T) {
 s,_:=fixture(t)
 s.identities["known-exp"]=map[string]AuthenticatedIdentity{
  "credential-a":{Principal:"principal-a",Tenant:"tenant-a",Plan:"basic",Token:"opaque-synthetic-token-a-0001"},
 }
 data:=httptest.NewServer(s.DataHandler());defer data.Close()
 cases:=[]struct{experiment,token string}{
  {"known-exp","Bearer opaque-synthetic-token-unknown-0003"},
  {"missing-exp","Bearer opaque-synthetic-token-a-0001"},
  {"known-exp","Bearer client-forged-token-000000000"},
  {"known-exp","Bearer remnant-synthetic-credential-a"},
  {"known-exp",""},
 }
 for _,tc:=range cases{
  req,_:=http.NewRequest(http.MethodGet,data.URL+"/v1/auth",nil)
  req.Header.Set("X-Remnant-Original-URI","/v1/response?experiment_id="+tc.experiment)
  if tc.token!=""{req.Header.Set("Authorization",tc.token)}
  resp,err:=http.DefaultClient.Do(req);if err!=nil{t.Fatal(err)};resp.Body.Close()
  if resp.StatusCode!=http.StatusUnauthorized{t.Fatalf("case %#v returned %d",tc,resp.StatusCode)}
  if resp.Header.Get("X-Remnant-Authenticated-Tenant")!=""{t.Fatal("unauthorized request received trusted identity")}
 }
}

func TestIdentityRegistrationRejectsUnsafeMappingAndDuplicate(t *testing.T) {
 s,_:=fixture(t)
 handler:=httptest.NewServer(s.ControlHandler("token"));defer handler.Close()
 send:=func(reg IdentityRegistration)int{
  raw,_:=json.Marshal(reg)
  req,_:=http.NewRequest(http.MethodPost,handler.URL+"/v1/control/identities",strings.NewReader(string(raw)))
  req.Header.Set("X-Remnant-Control-Token","token")
  resp,err:=http.DefaultClient.Do(req);if err!=nil{t.Fatal(err)};defer resp.Body.Close();return resp.StatusCode
 }
 good:=IdentityRegistration{ExperimentID:"identity-exp",Credentials:map[string]AuthenticatedIdentity{
  "credential-a":{Principal:"principal-a",Tenant:"tenant-a",Plan:"basic",Token:"opaque-synthetic-token-a-0001"},
 }}
 if code:=send(good);code!=http.StatusCreated{t.Fatalf("valid registration status=%d",code)}
 if code:=send(good);code!=http.StatusConflict{t.Fatalf("duplicate registration status=%d",code)}
 bad:=IdentityRegistration{ExperimentID:"bad-exp",Credentials:map[string]AuthenticatedIdentity{
  "credential-a":{Principal:"principal-a",Tenant:"tenant/a",Plan:"basic",Token:"opaque-synthetic-token-a-0001"},
 }}
 if code:=send(bad);code!=http.StatusBadRequest{t.Fatalf("unsafe mapping status=%d",code)}
}

func TestIdentityRegistrationRequiresControlToken(t *testing.T) {
 s,_:=fixture(t)
 handler:=httptest.NewServer(s.ControlHandler("required"));defer handler.Close()
 req,_:=http.NewRequest(http.MethodPost,handler.URL+"/v1/control/identities",strings.NewReader(`{"experiment_id":"e","credentials":{"credential-a":{"principal":"p","tenant":"t","plan":"basic"}}}`))
 resp,err:=http.DefaultClient.Do(req);if err!=nil{t.Fatal(err)};resp.Body.Close()
 if resp.StatusCode!=http.StatusUnauthorized{t.Fatalf("status=%d, want unauthorized",resp.StatusCode)}
}

func TestTrustedIdentityRequiresGatewayOriginalURI(t *testing.T) {
 s,_:=fixture(t)
 configure(t,s,Config{ExperimentID:"identity-exp",TrialID:"identity-trial",ScenarioID:"I03",Body:"synthetic"})
 s.identities["identity-exp"]=map[string]AuthenticatedIdentity{
  "credential-a":{Principal:"principal-a",Tenant:"tenant-a",Plan:"basic",Token:"opaque-synthetic-token-a-0001"},
 }
 ts:=httptest.NewServer(s.DataHandler());defer ts.Close()
 cases:=[]struct{name,originalURI string}{
  {"missing",""},
  {"relative","not-a-uri"},
  {"absolute","https://attacker.invalid/v1/response?experiment_id=identity-exp"},
  {"missing experiment","/v1/response?other=value"},
  {"unsafe experiment","/v1/response?experiment_id=bad%2Fscope"},
 }
 for _,tc:=range cases{
  t.Run(tc.name,func(t *testing.T){
   req,_:=http.NewRequest(http.MethodGet,ts.URL+"/v1/auth",nil)
   if tc.originalURI!=""{req.Header.Set("X-Remnant-Original-URI",tc.originalURI)}
   req.Header.Set("Authorization","Bearer opaque-synthetic-token-a-0001")
   resp,err:=http.DefaultClient.Do(req);if err!=nil{t.Fatal(err)};io.Copy(io.Discard,resp.Body);resp.Body.Close()
   if resp.StatusCode!=http.StatusUnauthorized{t.Fatalf("status=%d, want 401",resp.StatusCode)}
  })
 }
}
