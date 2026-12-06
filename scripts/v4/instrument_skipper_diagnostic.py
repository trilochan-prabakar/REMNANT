#!/usr/bin/env python3
"""Apply narrowly scoped, diagnostics-only instrumentation to pinned Skipper source."""
from __future__ import annotations

import argparse
from pathlib import Path


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(
            f"expected exactly one {label} anchor, found {count}; refusing to modify source"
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
    updated = original
    updated = replace_once(
        updated,
        "func (f *cacheFilter) coalesce(ctx filters.FilterContext, key string) {\n\treq := ctx.Request().Clone(context.Background())\n\n\tch := f.coldSF.DoChan(key, func() (any, error) {",
        "func (f *cacheFilter) coalesce(ctx filters.FilterContext, key string) {\n\treq := ctx.Request().Clone(context.Background())\n\treq.RequestURI = \"\" // Required for an outbound net/http client request.\n\n\tlog.WithFields(log.Fields{\n\t\t\"cache_key_fingerprint\": key[:12],\n\t\t\"filter_instance\":       fmt.Sprintf(\"%p\", f),\n\t\t\"route_id\":              ctx.RouteId(),\n\t}).Info(\"PRISM-DIAG coalesce_admission\")\n\n\tch := f.coldSF.DoChan(key, func() (any, error) {\n\t\tlog.WithFields(log.Fields{\n\t\t\t\"cache_key_fingerprint\": key[:12],\n\t\t\t\"filter_instance\":       fmt.Sprintf(\"%p\", f),\n\t\t\t\"route_id\":              ctx.RouteId(),\n\t\t}).Info(\"PRISM-DIAG coalesce_leader\")\n\t\tf.metrics.IncCounter(\"prism.coalesce_fetch_leader\")",
        "cold-miss clone and singleflight leader anchor",
    )
    updated = replace_once(
        updated,
        "\t})\n\n\tselect {\n\tcase res := <-ch:",
        "\t})\n\tf.metrics.IncCounter(\"prism.coalesce_do_chan_returned\")\n\n\tselect {\n\tcase res := <-ch:",
        "singleflight DoChan return anchor",
    )
    updated = replace_once(
        updated,
        "\t\trequestTime := time.Now()\n\t\tresp, err := f.fetch(req)\n\t\tif err != nil {\n\t\t\treturn nil, err\n\t\t}",
        "\t\trequestTime := time.Now()\n\t\tlog.WithFields(log.Fields{\n\t\t\t\"method\":              req.Method,\n\t\t\t\"url_is_absolute\":    req.URL != nil && req.URL.IsAbs(),\n\t\t\t\"url_scheme_present\": req.URL != nil && req.URL.Scheme != \"\",\n\t\t\t\"url_host_present\":   req.URL != nil && req.URL.Host != \"\",\n\t\t\t\"request_uri_set\":    req.RequestURI != \"\",\n\t\t}).Info(\"PRISM-DIAG coalesce_fetch_start\")\n\t\tresp, err := f.fetch(req)\n\t\tif err != nil {\n\t\t\tlog.WithFields(log.Fields{\n\t\t\t\t\"method\":              req.Method,\n\t\t\t\t\"url_is_absolute\":    req.URL != nil && req.URL.IsAbs(),\n\t\t\t\t\"url_scheme_present\": req.URL != nil && req.URL.Scheme != \"\",\n\t\t\t\t\"url_host_present\":   req.URL != nil && req.URL.Host != \"\",\n\t\t\t\t\"request_uri_set\":    req.RequestURI != \"\",\n\t\t\t}).WithError(err).Error(\"PRISM-DIAG coalesce_fetch_error\")\n\t\t\treturn nil, err\n\t\t}",
        "cold-miss fetch anchor",
    )
    updated = replace_once(
        updated,
        "\t\tif err != nil {\n\t\t\treturn nil, err\n\t\t}\n\n\t\tdirectives := parseCacheControl(resp.Header)",
        "\t\tif err != nil {\n\t\t\tlog.WithFields(log.Fields{\n\t\t\t\t\"method\": req.Method,\n\t\t\t\t\"response_status\": resp.StatusCode,\n\t\t\t}).WithError(err).Error(\"PRISM-DIAG coalesce_body_read_error\")\n\t\t\treturn nil, err\n\t\t}\n\n\t\tdirectives := parseCacheControl(resp.Header)",
        "cold-miss body-read error anchor",
    )
    updated = replace_once(
        updated,
        "\t\tif res.Err != nil || res.Val == nil {\n\t\t\tf.metrics.IncCounter(\"cache.coalesce_error\")",
        "\t\tif res.Err != nil || res.Val == nil {\n\t\t\tfields := log.Fields{\n\t\t\t\t\"singleflight_value_nil\": res.Val == nil,\n\t\t\t\t\"singleflight_shared\":    res.Shared,\n\t\t\t}\n\t\t\tif res.Err != nil {\n\t\t\t\tfields[\"singleflight_error\"] = res.Err.Error()\n\t\t\t}\n\t\t\tlog.WithFields(fields).Error(\"PRISM-DIAG singleflight_result_error\")\n\t\t\tf.metrics.IncCounter(\"cache.coalesce_error\")",
        "singleflight result error anchor",
    )
    updated = replace_once(
        updated,
        "func (f *cacheFilter) Request(ctx filters.FilterContext) {\n\t// Key is built from the already-filtered request: mutations by earlier filters",
        "func (f *cacheFilter) Request(ctx filters.FilterContext) {\n\tlog.WithFields(log.Fields{\n\t\t\"revalidate_header_present\": ctx.Request().Header.Get(revalidateHeader) != \"\",\n\t\t\"request_url_is_absolute\":   ctx.Request().URL != nil && ctx.Request().URL.IsAbs(),\n\t\t\"request_uri_set\":           ctx.Request().RequestURI != \"\",\n\t\t\"route_id\":                  ctx.RouteId(),\n\t}).Info(\"PRISM-DIAG request_entry\")\n\t// Key is built from the already-filtered request: mutations by earlier filters",
        "request entry marker anchor",
    )
    if updated == original:
        raise SystemExit("no source changes produced; refusing to write")
    path.write_text(updated, encoding="utf-8")
    print(f"instrumented {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
