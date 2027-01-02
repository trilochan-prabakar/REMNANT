package main
import ("encoding/json"; "fmt"; "net/url"; "strings")
type tenantRoute struct { Tenant string; Upstream string }
func parseTenantRouteMap(data []byte) (map[string]tenantRoute,error) {
 var routes map[string]tenantRoute
 if err:=json.Unmarshal(data,&routes); err!=nil{return nil,fmt.Errorf("decode tenant route map: %w",err)}
 if len(routes)==0{return nil,fmt.Errorf("tenant route map must not be empty")}
 normalized:=make(map[string]tenantRoute,len(routes))
 for host,route:=range routes {
  host=strings.ToLower(strings.TrimSpace(host))
  if host=="" || strings.Contains(host,":"){return nil,fmt.Errorf("invalid authority key %q",host)}
  if strings.TrimSpace(route.Tenant)==""{return nil,fmt.Errorf("route %q has empty tenant identity",host)}
  upstream,err:=url.Parse(route.Upstream)
  if err!=nil || (upstream.Scheme!="http" && upstream.Scheme!="https") || upstream.Host=="" {return nil,fmt.Errorf("route %q has invalid upstream %q",host,route.Upstream)}
  route.Tenant=strings.TrimSpace(route.Tenant); route.Upstream=upstream.String(); normalized[host]=route
 }
 return normalized,nil
}
