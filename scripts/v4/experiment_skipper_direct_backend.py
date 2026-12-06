#!/usr/bin/env python3
"""Apply an isolated direct-backend cold-miss experiment to pinned Skipper source."""
from __future__ import annotations

import argparse
from pathlib import Path


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(
            f"expected exactly one {label} anchor, found {count}; refusing experiment"
        )
    return source.replace(old, new, 1)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source_root", type=Path)
    args = parser.parse_args()
    path = args.source_root / "filters" / "cache" / "filter.go"
    if not path.is_file():
        raise SystemExit(f"pinned Skipper source file not found: {path}")

    original = path.read_text(encoding="utf-8")
    anchor = """func (f *cacheFilter) coalesce(ctx filters.FilterContext, key string) {
\treq := ctx.Request().Clone(context.Background())"""
    replacement = """func (f *cacheFilter) coalesce(ctx filters.FilterContext, key string) {
\tbackendURL := ctx.BackendUrl()
\toutgoingHost := ctx.OutgoingHost()
\treq := ctx.Request().Clone(context.Background())
\tif req.URL == nil {
\t\tlog.Error("PRISM-DIRECT request_url_missing")
\t\treturn
\t}
\tif backendURL != "" {
\t\tbackend, err := url.Parse(backendURL)
\t\tif err != nil {
\t\t\tlog.WithError(err).Error("PRISM-DIRECT backend_url_invalid")
\t\t\treturn
\t\t}
\t\tif backend.Scheme == "" || backend.Host == "" {
\t\t\tlog.Error("PRISM-DIRECT backend_url_incomplete")
\t\t\treturn
\t\t}
\t\treq.URL.Scheme, req.URL.Host = backend.Scheme, backend.Host
\t\treq.Host = outgoingHost
\t} else if !req.URL.IsAbs() {
\t\tlog.Error("PRISM-DIRECT backend_url_missing_for_relative_request")
\t\treturn
\t}
\treq.RequestURI = ""
\tlog.WithFields(log.Fields{
\t\t"backend_url_present":   true,
\t\t"outgoing_host_present": outgoingHost != "",
\t\t"url_is_absolute":      req.URL.IsAbs(),
\t\t"url_scheme_present":   req.URL.Scheme != "",
\t\t"url_host_present":     req.URL.Host != "",
\t\t"request_uri_set":      req.RequestURI != "",
\t}).Info("PRISM-DIRECT backend_request")"""
    updated = replace_once(
        original,
        anchor,
        replacement,
        "cold-miss request construction",
    )
    if updated == original:
        raise SystemExit("no experiment change produced; refusing to write")
    path.write_text(updated, encoding="utf-8")
    print(f"applied direct-backend experiment to {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
