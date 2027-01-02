package main
import "testing"
func TestParseTenantRouteMapAcceptsMultipleTenants(t *testing.T){ data:=[]byte("{\"tenant-a.lab.test\":{\"tenant\":\"tenant-a\",\"upstream\":\"http://127.0.0.1:9101\"},\"tenant-c.lab.test\":{\"tenant\":\"tenant-c\",\"upstream\":\"http://127.0.0.1:9103\"}}"); routes,err:=parseTenantRouteMap(data); if err!=nil{t.Fatal(err)}; if len(routes)!=2 || routes["tenant-c.lab.test"].Tenant!="tenant-c"{t.Fatalf("unexpected routes: %#v",routes)} }
func TestParseTenantRouteMapRejectsInvalidUpstream(t *testing.T){ _,err:=parseTenantRouteMap([]byte("{\"tenant-a.lab.test\":{\"tenant\":\"tenant-a\",\"upstream\":\"file:///tmp/x\"}}")); if err==nil{t.Fatal("expected invalid upstream error")} }
func TestParseTenantRouteMapRejectsEmptyTenant(t *testing.T){ _,err:=parseTenantRouteMap([]byte("{\"tenant-a.lab.test\":{\"tenant\":\"\",\"upstream\":\"http://127.0.0.1:9101\"}}")); if err==nil{t.Fatal("expected empty tenant error")} }
