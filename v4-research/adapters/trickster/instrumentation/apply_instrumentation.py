from pathlib import Path

def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one source match, found {count}")
    return source.replace(old, new, 1)

opc_path = Path("pkg/proxy/engines/objectproxycache.go")
opc = opc_path.read_text(encoding="utf-8")

opc = replace_once(
    opc,
'''\t\tif err := pcf.AddClient(pr.responseWriter); err != nil {
\t\t\tabortOnCopyError(pr.responseWriter, pr.Request, err)
\t\t\treturn err
\t\t}
\t\treturn nil
\t}

\tctx, span := tspan.NewChildSpan''',
'''\t\tif err := pcf.AddClient(remnantPCFClient(pr, pr.responseWriter, "follower_existing_session")); err != nil {
\t\t\tabortOnCopyError(pr.responseWriter, pr.Request, err)
\t\t\treturn err
\t\t}
\t\treturn nil
\t}

\tctx, span := tspan.NewChildSpan''',
    "existing-session AddClient wrapper",
)

opc = replace_once(
    opc,
'''\tvar pcf ProgressiveCollapseForwarder
\tif (contentLength < 0 || (contentLength > 0 && contentLength < int64(o.MaxObjectSizeBytes))) &&
\t\tcollapseEligible(pr.Request, resp.StatusCode, resp.Header, pr.rsc.PathConfig) {
\t\tpr.writeResponseHeader()
\t\tpcf = NewPCF(resp, contentLength, int64(o.MaxObjectSizeBytes))
\t}
\tif pcf == nil {
\t\treturn serveUncollapsed(pr, resp, reader)
\t}
    "PCF eligibility decision",
)

opc = replace_once(
    opc,
'''\t\t\tif err := existingPCF.AddClient(pr.responseWriter); err != nil {
\t\t\t\tabortOnCopyError(pr.responseWriter, pr.Request, err)
\t\t\t\treturn err
\t\t\t}
\t\t\treturn nil
\t\t}

\t\tpr.cachingPolicy.Merge''',
'''\t\t\tif err := existingPCF.AddClient(remnantPCFClient(pr, pr.responseWriter, "follower_race_join")); err != nil {
\t\t\t\tabortOnCopyError(pr.responseWriter, pr.Request, err)
\t\t\t\treturn err
\t\t\t}
\t\t\treturn nil
\t\t}

\t\tremnantPCFEventWithFlightHash(pr, "pcf_session_created", "leader", logging.Pairs{
\t\t\t"content_length": contentLength,
\t\t\t"max_object_size_bytes": o.MaxObjectSizeBytes,
\t\t}, flightIDHash)
\t\tpr.cachingPolicy.Merge''',
    "LoadOrStore follower/leader branches",
)

opc = replace_once(
    opc,
'''\t\t\tdefault:
\t\t\t\tpcf.Close()
\t\t\t}
\t\t})''',
'''\t\t\tdefault:
\t\t\t\tpcf.Close()
\t\t\t}
\t\t\tremnantPCFEventWithFlightHash(pr, "pcf_session_copy_finished", "leader", logging.Pairs{
\t\t\t\t"bytes_written": n,
\t\t\t\t"copy_failed": err != nil,
\t\t\t}, flightIDHash)
\t\t})''',
    "PCF copy completion",
)

opc = replace_once(
    opc,
'''\t\tif err := pcf.AddClient(pr.responseWriter); err != nil {
\t\t\tabortOnCopyError(pr.responseWriter, pr.Request, err)
\t\t\treturn err
\t\t}

\t\treturn handleAllWrites(pr)''',
'''\t\tif err := pcf.AddClient(remnantPCFClientWithFlightHash(pr, pr.responseWriter, "leader", flightIDHash)); err != nil {
\t\t\tabortOnCopyError(pr.responseWriter, pr.Request, err)
\t\t\treturn err
\t\t}

\t\treturn handleAllWrites(pr)''',
    "leader AddClient wrapper",
)

opc = replace_once(
    opc,
'''\t\tif err := pcf.AddClient(writer); err != nil {
\t\t\ttspan.SetAttributes(rsc.Tracer, span, attribute.String("cache.status", status.LookupStatusError.String()))
\t\t\tabortOnCopyError(writer, r, err)
\t\t\treturn nil, status.LookupStatusError
\t\t}
\t\ttspan.SetAttributes(rsc.Tracer, span, attribute.String("cache.status", status.LookupStatusProxyHit.String()))''',
'''\t\tif err := pcf.AddClient(remnantPCFClient(pr, writer, "follower_existing_session_fastpath")); err != nil {
\t\t\ttspan.SetAttributes(rsc.Tracer, span, attribute.String("cache.status", status.LookupStatusError.String()))
\t\t\tabortOnCopyError(writer, r, err)
\t\t\treturn nil, status.LookupStatusError
\t\t}
\t\ttspan.SetAttributes(rsc.Tracer, span, attribute.String("cache.status", status.LookupStatusProxyHit.String()))''',
    "existing-session fast-path wrapper",
)

opc = replace_once(
    opc,
'''\tpr.writeResponseHeader()
\tpr.responseWriter = PrepareResponseWriter(pr.responseWriter, resp.StatusCode, resp.Header, nil)''',
'''\tpr.responseWriter = PrepareResponseWriter(pr.responseWriter, resp.StatusCode, resp.Header, nil)''',
    "remove late leader response-header mutation after PCF snapshot",
)
opc_path.write_text(opc, encoding="utf-8")

pcf_path = Path("pkg/proxy/engines/progressive_collapse_forwarder.go")
pcf = pcf_path.read_text(encoding="utf-8")
pcf = replace_once(
    pcf,
'''func (pcf *progressiveCollapseForwarder) AddClient(w io.Writer) error {
\tpcf.clientCount.Add(1)
\tvar readIndex uint64''',
'''func (pcf *progressiveCollapseForwarder) AddClient(w io.Writer) error {
\tpcf.clientCount.Add(1)
\tif observer, ok := w.(interface{ remnantPCFAttachStarted() }); ok {
\t\tobserver.remnantPCFAttachStarted()
\t}
\tvar readIndex uint64''',
    "AddClient registration hook",
)
pcf = replace_once(
    pcf,
'''// NewPCF returns a new instance of a ProgressiveCollapseForwarder. A negative''',
'''// clonePCFResponseHeader makes the response and mutable Header map private.
// Body and Trailer remain shared: PCF streams the body and net/http may populate
// trailers only after body delivery completes.
func clonePCFResponseHeader(resp *http.Response) *http.Response {
\tif resp == nil {
\t\treturn nil
\t}
\tcopy := *resp
\tcopy.Header = resp.Header.Clone()
\tif copy.Trailer != nil {
\t\tcopy.Trailer = resp.Trailer.Clone()
\t}
\treturn &copy
}
// NewPCF returns a new instance of a ProgressiveCollapseForwarder. A negative''',
    "insert PCF response clone helper",
)
pcf = replace_once(
    pcf,
'''\tpcf := &progressiveCollapseForwarder{
\t\tresp:           resp,''',
'''\tpcf := &progressiveCollapseForwarder{
\t\tresp:           clonePCFResponseHeader(resp),''',
    "snapshot response on PCF creation",
)
pcf = replace_once(
    pcf,
'''// NewPCF returns a new instance of a ProgressiveCollapseForwarder. A negative''',
'''// clonePCFResponseHeader makes the response and mutable Header map private.
// Body and Trailer remain shared: PCF streams the body and net/http may populate
// trailers only after body delivery completes.
func clonePCFResponseHeader(resp *http.Response) *http.Response {
\tif resp == nil {
\t\treturn nil
\t}
\tcopy := *resp
\tcopy.Header = resp.Header.Clone()
\treturn &copy
}

// NewPCF returns a new instance of a ProgressiveCollapseForwarder. A negative''',
    "insert PCF response clone helper",
)
pcf = replace_once(
    pcf,
'''\tpcf := &progressiveCollapseForwarder{
\t\tresp:           resp,''',
'''\tpcf := &progressiveCollapseForwarder{
\t\tresp:           clonePCFResponseHeader(resp),''',
    "snapshot response at PCF construction",
)
pcf = replace_once(
    pcf,
'''// GetResp returns the response from the original request
func (pcf *progressiveCollapseForwarder) GetResp() *http.Response {
\treturn pcf.resp
}''',
'''// GetResp returns a recipient-private response and Header snapshot.
func (pcf *progressiveCollapseForwarder) GetResp() *http.Response {
\treturn clonePCFResponseHeader(pcf.resp)
}''',
    "return isolated response headers per PCF recipient",
)


print("instrumentation patch applied; all seven source anchors matched exactly")
