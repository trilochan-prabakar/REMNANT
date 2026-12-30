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
'''		if err := pcf.AddClient(pr.responseWriter); err != nil {
			abortOnCopyError(pr.responseWriter, pr.Request, err)
			return err
		}
		return nil
	}

	ctx, span := tspan.NewChildSpan''',
'''		if err := pcf.AddClient(remnantPCFClient(pr, pr.responseWriter, "follower_existing_session")); err != nil {
			abortOnCopyError(pr.responseWriter, pr.Request, err)
			return err
		}
		return nil
	}

	ctx, span := tspan.NewChildSpan''',
    "existing-session AddClient wrapper",
)

opc = replace_once(
    opc,
'''	var pcf ProgressiveCollapseForwarder
	if (contentLength < 0 || (contentLength > 0 && contentLength < int64(o.MaxObjectSizeBytes))) &&
		collapseEligible(pr.Request, resp.StatusCode, resp.Header, pr.rsc.PathConfig) {
		pr.writeResponseHeader()
		pcf = NewPCF(resp, contentLength, int64(o.MaxObjectSizeBytes))
	}
	if pcf == nil {
		return serveUncollapsed(pr, resp, reader)
	}
''',
'''	var pcf ProgressiveCollapseForwarder
	if (contentLength < 0 || (contentLength > 0 && contentLength < int64(o.MaxObjectSizeBytes))) &&
		collapseEligible(pr.Request, resp.StatusCode, resp.Header, pr.rsc.PathConfig) {
		pr.writeResponseHeader()
		pcf = NewPCF(resp, contentLength, int64(o.MaxObjectSizeBytes))
	}
	if pcf == nil {
		return serveUncollapsed(pr, resp, reader)
	}
''',
    "PCF eligibility decision",
)

opc = replace_once(
    opc,
'''			if err := existingPCF.AddClient(pr.responseWriter); err != nil {
				abortOnCopyError(pr.responseWriter, pr.Request, err)
				return err
			}
			return nil
		}

		pr.cachingPolicy.Merge''',
'''			if err := existingPCF.AddClient(remnantPCFClient(pr, pr.responseWriter, "follower_race_join")); err != nil {
				abortOnCopyError(pr.responseWriter, pr.Request, err)
				return err
			}
			return nil
		}

		remnantPCFEventWithFlightHash(pr, "pcf_session_created", "leader", logging.Pairs{
			"content_length": contentLength,
			"max_object_size_bytes": o.MaxObjectSizeBytes,
		}, flightIDHash)
		pr.cachingPolicy.Merge''',
    "LoadOrStore follower/leader branches",
)

opc = replace_once(
    opc,
'''			default:
				pcf.Close()
			}
		})''',
'''			default:
				pcf.Close()
			}
			remnantPCFEventWithFlightHash(pr, "pcf_session_copy_finished", "leader", logging.Pairs{
				"bytes_written": n,
				"copy_failed": err != nil,
			}, flightIDHash)
		})''',
    "PCF copy completion",
)

opc = replace_once(
    opc,
'''		if err := pcf.AddClient(pr.responseWriter); err != nil {
			abortOnCopyError(pr.responseWriter, pr.Request, err)
			return err
		}

		return handleAllWrites(pr)''',
'''		if err := pcf.AddClient(remnantPCFClientWithFlightHash(pr, pr.responseWriter, "leader", flightIDHash)); err != nil {
			abortOnCopyError(pr.responseWriter, pr.Request, err)
			return err
		}

		return handleAllWrites(pr)''',
    "leader AddClient wrapper",
)

opc = replace_once(
    opc,
'''		if err := pcf.AddClient(writer); err != nil {
			tspan.SetAttributes(rsc.Tracer, span, attribute.String("cache.status", status.LookupStatusError.String()))
			abortOnCopyError(writer, r, err)
			return nil, status.LookupStatusError
		}
		tspan.SetAttributes(rsc.Tracer, span, attribute.String("cache.status", status.LookupStatusProxyHit.String()))''',
'''		if err := pcf.AddClient(remnantPCFClient(pr, writer, "follower_existing_session_fastpath")); err != nil {
			tspan.SetAttributes(rsc.Tracer, span, attribute.String("cache.status", status.LookupStatusError.String()))
			abortOnCopyError(writer, r, err)
			return nil, status.LookupStatusError
		}
		tspan.SetAttributes(rsc.Tracer, span, attribute.String("cache.status", status.LookupStatusProxyHit.String()))''',
    "existing-session fast-path wrapper",
)

opc = replace_once(
    opc,
'''	pr.writeResponseHeader()
	pr.responseWriter = PrepareResponseWriter(pr.responseWriter, resp.StatusCode, resp.Header, nil)''',
'''	pr.responseWriter = PrepareResponseWriter(pr.responseWriter, resp.StatusCode, resp.Header, nil)''',
    "remove late leader response-header mutation after PCF snapshot",
)
opc_path.write_text(opc, encoding="utf-8")

pcf_path = Path("pkg/proxy/engines/progressive_collapse_forwarder.go")
pcf = pcf_path.read_text(encoding="utf-8")
pcf = replace_once(
    pcf,
'''func (pcf *progressiveCollapseForwarder) AddClient(w io.Writer) error {
	pcf.clientCount.Add(1)
	var readIndex uint64''',
'''func (pcf *progressiveCollapseForwarder) AddClient(w io.Writer) error {
	pcf.clientCount.Add(1)
	if observer, ok := w.(interface{ remnantPCFAttachStarted() }); ok {
		observer.remnantPCFAttachStarted()
	}
	var readIndex uint64''',
    "AddClient registration hook",
)
pcf = replace_once(
    pcf,
'''// NewPCF returns a new instance of a ProgressiveCollapseForwarder. A negative''',
'''// clonePCFResponseHeader makes the response and mutable Header map private.
// Body and Trailer remain shared: PCF streams the body and net/http may populate
// trailers only after body delivery completes.
func clonePCFResponseHeader(resp *http.Response) *http.Response {
	if resp == nil {
		return nil
	}
	copy := *resp
	copy.Header = resp.Header.Clone()
	if copy.Trailer != nil {
		copy.Trailer = resp.Trailer.Clone()
	}
	return &copy
}
// NewPCF returns a new instance of a ProgressiveCollapseForwarder. A negative''',
    "insert PCF response clone helper",
)
pcf = replace_once(
    pcf,
'''	pcf := &progressiveCollapseForwarder{
		resp:           resp,''',
'''	pcf := &progressiveCollapseForwarder{
		resp:           clonePCFResponseHeader(resp),''',
    "snapshot response on PCF creation",
)
pcf = replace_once(
    pcf,
'''// NewPCF returns a new instance of a ProgressiveCollapseForwarder. A negative''',
'''// clonePCFResponseHeader makes the response and mutable Header map private.
// Body and Trailer remain shared: PCF streams the body and net/http may populate
// trailers only after body delivery completes.
func clonePCFResponseHeader(resp *http.Response) *http.Response {
	if resp == nil {
		return nil
	}
	copy := *resp
	copy.Header = resp.Header.Clone()
	return &copy
}

// NewPCF returns a new instance of a ProgressiveCollapseForwarder. A negative''',
    "insert PCF response clone helper",
)
pcf = replace_once(
    pcf,
'''	pcf := &progressiveCollapseForwarder{
		resp:           resp,''',
'''	pcf := &progressiveCollapseForwarder{
		resp:           clonePCFResponseHeader(resp),''',
    "snapshot response at PCF construction",
)
pcf = replace_once(
    pcf,
'''// GetResp returns the response from the original request
func (pcf *progressiveCollapseForwarder) GetResp() *http.Response {
	return pcf.resp
}''',
'''// GetResp returns a recipient-private response and Header snapshot.
func (pcf *progressiveCollapseForwarder) GetResp() *http.Response {
	return clonePCFResponseHeader(pcf.resp)
}''',
    "return isolated response headers per PCF recipient",
)


print("instrumentation patch applied; all seven source anchors matched exactly")
