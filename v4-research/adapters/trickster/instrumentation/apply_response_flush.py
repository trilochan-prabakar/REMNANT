from pathlib import Path

def replace_once(path: str, source: str, old: str, new: str, label: str) -> None:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one source match, found {count}")
    Path(path).write_text(source.replace(old, new, 1), encoding="utf-8")

pcf_path = "pkg/proxy/engines/progressive_collapse_forwarder.go"
pcf = Path(pcf_path).read_text(encoding="utf-8")
replace_once(
    pcf_path, pcf,
'''func (pcf *progressiveCollapseForwarder) AddClient(w io.Writer) error {
\tpcf.clientCount.Add(1)
\tvar readIndex uint64''',
'''func (pcf *progressiveCollapseForwarder) AddClient(w io.Writer) error {
\tpcf.clientCount.Add(1)
\tif observer, ok := w.(interface{ remnantPCFAttachStarted() error }); ok {
\t\tif err := observer.remnantPCFAttachStarted(); err != nil {
\t\t\tpcf.clientCount.Add(-1)
\t\t\tpcf.clientCond.L.Lock()
\t\t\tpcf.clientCond.Broadcast()
\t\t\tpcf.clientCond.L.Unlock()
\t\t\treturn err
\t\t}
\t}
\tvar readIndex uint64''',
    "PCF attach header flush hook",
)

singleflight_path = "pkg/proxy/engines/singleflight.go"
singleflight = Path(singleflight_path).read_text(encoding="utf-8")
replace_once(
    singleflight_path, singleflight,
'''func (c *sfResponseCapture) WriteHeader(statusCode int) {
\tif rw, ok := c.inner.(http.ResponseWriter); ok {
\t\trw.WriteHeader(statusCode)
\t}
}
''',
'''func (c *sfResponseCapture) WriteHeader(statusCode int) {
\tif rw, ok := c.inner.(http.ResponseWriter); ok {
\t\trw.WriteHeader(statusCode)
\t}
}

// Unwrap exposes the network writer to http.ResponseController so PCF can
// flush committed headers through the singleflight capture layer.
func (c *sfResponseCapture) Unwrap() http.ResponseWriter {
\trw, ok := c.inner.(http.ResponseWriter)
\tif !ok {
\t\treturn nil
\t}
\treturn rw
}
''',
    "singleflight response writer unwrap",
)
print("applied PCF response-header flush patch")
