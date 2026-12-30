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
	pcf.clientCount.Add(1)
	if observer, ok := w.(interface{ remnantPCFAttachStarted() }); ok {
		observer.remnantPCFAttachStarted()
	}
	var readIndex uint64''',
'''func (pcf *progressiveCollapseForwarder) AddClient(w io.Writer) error {
	pcf.clientCount.Add(1)
	if observer, ok := w.(interface{ remnantPCFAttachStarted() error }); ok {
		if err := observer.remnantPCFAttachStarted(); err != nil {
			pcf.clientCount.Add(-1)
			pcf.clientCond.L.Lock()
			pcf.clientCond.Broadcast()
			pcf.clientCond.L.Unlock()
			return err
		}
	}
	var readIndex uint64''',
    "PCF attach header flush hook",
)

replace_once(
    pcf_path, Path(pcf_path).read_text(encoding="utf-8"),
'''\t\tif n > 0 {
\t\t\tif _, werr := w.Write(buf[0:n]); werr != nil {
\t\t\t\terr = werr
\t\t\t\tbreak
\t\t\t}
\t\t\treadIndex++
\t\t}''',
'''\t\tif n > 0 {
\t\t\tif _, werr := w.Write(buf[0:n]); werr != nil {
\t\t\t\terr = werr
\t\t\t\tbreak
\t\t\t}
\t\t\tif observer, ok := w.(interface{ remnantPCFChunkWritten(int) error }); ok {
\t\t\t\tif ferr := observer.remnantPCFChunkWritten(n); ferr != nil {
\t\t\t\t\terr = ferr
\t\t\t\t\tbreak
\t\t\t\t}
\t\t\t}
\t\t\treadIndex++
\t\t}''',
    "PCF progressive body-chunk flush hook",
)

singleflight_path = "pkg/proxy/engines/singleflight.go"
singleflight = Path(singleflight_path).read_text(encoding="utf-8")
replace_once(
    singleflight_path, singleflight,
'''func (c *sfResponseCapture) WriteHeader(statusCode int) {
	if rw, ok := c.inner.(http.ResponseWriter); ok {
		rw.WriteHeader(statusCode)
	}
}
''',
'''func (c *sfResponseCapture) WriteHeader(statusCode int) {
	if rw, ok := c.inner.(http.ResponseWriter); ok {
		rw.WriteHeader(statusCode)
	}
}

// Unwrap exposes the network writer to http.ResponseController so PCF can
// flush committed headers through the singleflight capture layer.
func (c *sfResponseCapture) Unwrap() http.ResponseWriter {
	rw, ok := c.inner.(http.ResponseWriter)
	if !ok {
		return nil
	}
	return rw
}
''',
    "singleflight response writer unwrap",
)

print("applied PCF response-header flush patch")
