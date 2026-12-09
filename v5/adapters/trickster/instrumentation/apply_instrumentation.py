from pathlib import Path

path = Path("pkg/proxy/engines/objectproxycache.go")
source = path.read_text(encoding="utf-8")

def replace_once(old: str, new: str, label: str) -> None:
    global source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one source match, found {count}")
    source = source.replace(old, new, 1)

replace_once(
'''\t\tif err := pcf.AddClient(pr.responseWriter); err != nil {
\t\t\tabortOnCopyError(pr.responseWriter, pr.Request, err)
\t\t\treturn err
\t\t}
\t\treturn nil
\t}

\tctx, span := tspan.NewChildSpan''',
'''\t\tif err := pcf.AddClient(pr.responseWriter); err != nil {
\t\t\tabortOnCopyError(pr.responseWriter, pr.Request, err)
\t\t\treturn err
\t\t}
\t\tremnantPCFEvent(pr, "pcf_client_attached", "follower_existing_session", nil)
\t\treturn nil
\t}

\tctx, span := tspan.NewChildSpan''',
"existing-session AddClient")

replace_once(
'''\tvar pcf ProgressiveCollapseForwarder
\tif (contentLength < 0 || (contentLength > 0 && contentLength < int64(o.MaxObjectSizeBytes))) &&
\t\tcollapseEligible(pr.Request, resp.StatusCode, resp.Header, pr.rsc.PathConfig) {
\t\tpcf = NewPCF(resp, contentLength, int64(o.MaxObjectSizeBytes))
\t}
\tif pcf == nil {
\t\treturn serveUncollapsed(pr, resp, reader)
\t}''',
'''\tvar pcf ProgressiveCollapseForwarder
\tsizeEligible := contentLength < 0 || (contentLength > 0 && contentLength < int64(o.MaxObjectSizeBytes))
\tresponseEligible := collapseEligible(pr.Request, resp.StatusCode, resp.Header, pr.rsc.PathConfig)
\tremnantPCFEvent(pr, "pcf_candidate_evaluated", "leader", logging.Pairs{
\t\t"content_length": contentLength,
\t\t"max_object_size_bytes": o.MaxObjectSizeBytes,
\t\t"size_eligible": sizeEligible,
\t\t"response_eligible": responseEligible,
\t})
\tif sizeEligible && responseEligible {
\t\tpcf = NewPCF(resp, contentLength, int64(o.MaxObjectSizeBytes))
\t}
\tif pcf == nil {
\t\tremnantPCFEvent(pr, "pcf_session_not_created", "leader", logging.Pairs{
\t\t\t"content_length": contentLength,
\t\t\t"size_eligible": sizeEligible,
\t\t\t"response_eligible": responseEligible,
\t\t})
\t\treturn serveUncollapsed(pr, resp, reader)
\t}''',
"PCF eligibility decision")

replace_once(
'''\t\t\tif err := existingPCF.AddClient(pr.responseWriter); err != nil {
\t\t\t\tabortOnCopyError(pr.responseWriter, pr.Request, err)
\t\t\t\treturn err
\t\t\t}
\t\t\treturn nil
\t\t}

\t\tpr.cachingPolicy.Merge''',
'''\t\t\tif err := existingPCF.AddClient(pr.responseWriter); err != nil {
\t\t\t\tabortOnCopyError(pr.responseWriter, pr.Request, err)
\t\t\t\treturn err
\t\t\t}
\t\t\tremnantPCFEvent(pr, "pcf_client_attached", "follower_race_join", nil)
\t\t\treturn nil
\t\t}

\t\tremnantPCFEvent(pr, "pcf_session_created", "leader", logging.Pairs{
\t\t\t"content_length": contentLength,
\t\t\t"max_object_size_bytes": o.MaxObjectSizeBytes,
\t\t})
\t\tpr.cachingPolicy.Merge''',
"LoadOrStore leader/follower branches")

replace_once(
'''\t\t\tdefault:
\t\t\t\tpcf.Close()
\t\t\t}
\t\t})''',
'''\t\t\tdefault:
\t\t\t\tpcf.Close()
\t\t\t}
\t\t\tremnantPCFEvent(pr, "pcf_session_copy_finished", "leader", logging.Pairs{
\t\t\t\t"bytes_written": n,
\t\t\t\t"copy_failed": err != nil,
\t\t\t})
\t\t})''',
"PCF copy completion")

replace_once(
'''\t\tif err := pcf.AddClient(pr.responseWriter); err != nil {
\t\t\tabortOnCopyError(pr.responseWriter, pr.Request, err)
\t\t\treturn err
\t\t}

\t\treturn handleAllWrites(pr)''',
'''\t\tif err := pcf.AddClient(pr.responseWriter); err != nil {
\t\t\tabortOnCopyError(pr.responseWriter, pr.Request, err)
\t\t\treturn err
\t\t}
\t\tremnantPCFEvent(pr, "pcf_client_attached", "leader", nil)

\t\treturn handleAllWrites(pr)''',
"leader AddClient")

replace_once(
'''\t\tif err := pcf.AddClient(writer); err != nil {
\t\t\ttspan.SetAttributes(rsc.Tracer, span, attribute.String("cache.status", status.LookupStatusError.String()))
\t\t\tabortOnCopyError(writer, r, err)
\t\t\treturn nil, status.LookupStatusError
\t\t}
\t\ttspan.SetAttributes(rsc.Tracer, span, attribute.String("cache.status", status.LookupStatusProxyHit.String()))''',
'''\t\tif err := pcf.AddClient(writer); err != nil {
\t\t\ttspan.SetAttributes(rsc.Tracer, span, attribute.String("cache.status", status.LookupStatusError.String()))
\t\t\tabortOnCopyError(writer, r, err)
\t\t\treturn nil, status.LookupStatusError
\t\t}
\t\tremnantPCFEvent(pr, "pcf_client_attached", "follower_existing_session_fastpath", nil)
\t\ttspan.SetAttributes(rsc.Tracer, span, attribute.String("cache.status", status.LookupStatusProxyHit.String()))''',
"existing-session fast path")

path.write_text(source, encoding="utf-8")
print("instrumentation patch applied; all six source anchors matched exactly")
