#!/usr/bin/env python3
"""Apply an isolated Skipper cold-miss loopback-replay experiment."""
from __future__ import annotations
import argparse
from pathlib import Path

def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"expected exactly one {label} anchor, found {count}; refusing experiment")
    return source.replace(old, new, 1)

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source_root", type=Path)
    args = parser.parse_args()
    path = args.source_root / "filters" / "cache" / "filter.go"
    if not path.is_file():
        raise SystemExit(f"pinned Skipper source file not found: {path}")
    original = path.read_text(encoding="utf-8")
    anchor = """\treq := ctx.Request().Clone(context.Background())
\tlog.WithFields(log.Fields{
\t\t"method":              req.Method,
\t\t"url_is_absolute":    req.URL != nil && req.URL.IsAbs(),
\t\t"url_scheme_present": req.URL != nil && req.URL.Scheme != "",
\t\t"url_host_present":   req.URL != nil && req.URL.Host != "",
\t\t"request_uri_set":    req.RequestURI != "",
\t}).Info("PRISM-DIAG coalesce_request_cloned")"""
    replacement = """\toriginal := ctx.Request()
\tlog.WithFields(log.Fields{
\t\t"method":                      original.Method,
\t\t"url_is_absolute":            original.URL != nil && original.URL.IsAbs(),
\t\t"url_scheme_present":         original.URL != nil && original.URL.Scheme != "",
\t\t"url_host_present":           original.URL != nil && original.URL.Host != "",
\t\t"request_uri_set":            original.RequestURI != "",
\t\t"original_request_available": ctx.OriginalRequest() != nil,
\t}).Info("PRISM-EXPERIMENT original_request")

\t// Re-enter Skipper's own listener, following the pinned RFC-mode revalidation path.
\treq := revalidationRequest(ctx).Clone(context.Background())
\treq.Header.Set(revalidateHeader, "1")
\treq.URL.Scheme, req.URL.Host = "http", f.listenAddr
\treq.RequestURI = ""
\tlog.WithFields(log.Fields{
\t\t"method":               req.Method,
\t\t"url_is_absolute":     req.URL != nil && req.URL.IsAbs(),
\t\t"url_scheme_present":  req.URL != nil && req.URL.Scheme != "",
\t\t"url_host_present":    req.URL != nil && req.URL.Host != "",
\t\t"request_uri_set":     req.RequestURI != "",
\t\t"listen_addr_present": f.listenAddr != "",
\t}).Info("PRISM-EXPERIMENT loopback_request")"""
    updated = replace_once(original, anchor, replacement, "instrumented cold-miss request construction")
    if updated == original:
        raise SystemExit("no experiment change produced; refusing to write")
    path.write_text(updated, encoding="utf-8")
    print(f"applied isolated loopback experiment to {path}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
