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
\t\tpcf = NewPCF(resp, contentLength, int64(o.MaxObjectSizeBytes))
\t}
\tif pcf == nil {
\t\treturn serveUncollapsed(pr, resp, reader)
\t}''',
'''\tflightIDHash := remnantPCFKeyHash(pr.key)
\tvar pcf ProgressiveCollapseForwarder
\tsizeEligible := contentLength < 0 || (contentLength > 0 && contentLength < int64(o.MaxObjectSizeBytes))
\tresponseEligible := collapseEligible(pr.Request, resp.StatusCode, resp.Header, pr.rsc.PathConfig)
\tremnantPCFEventWithFlightHash(pr, "pcf_candidate_evaluated", "leader", logging.Pairs{
\t\t"content_length": contentLength,
\t\t"max_object_size_bytes": o.MaxObjectSizeBytes,
\t\t"size_eligible": sizeEligible,
\t\t"response_eligible": responseEligible,
\t}, flightIDHash)
\tif sizeEligible && responseEligible {
\t\tpcf = NewPCF(resp, contentLength, int64(o.MaxObjectSizeBytes))
\t}
\tif pcf == nil {
\t\tremnantPCFEventWithFlightHash(pr, "pcf_session_not_created", "leader", logging.Pairs{
\t\t\t"content_length": contentLength,
\t\t\t"size_eligible": sizeEligible,
\t\t\t"response_eligible": responseEligible,
\t\t}, flightIDHash)
\t\treturn serveUncollapsed(pr, resp, reader)
\t}''',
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
pcf_path.write_text(pcf, encoding="utf-8")

print("instrumentation patch applied; all seven source anchors matched exactly")
