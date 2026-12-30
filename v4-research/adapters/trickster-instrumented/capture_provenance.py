#!/usr/bin/env python3
"""Capture explicit provenance for the local, instrumented Trickster build."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect(reference: str) -> dict:
    result = subprocess.run(
        ["docker", "image", "inspect", reference],
        check=True, capture_output=True, text=True, timeout=30,
    )
    item = json.loads(result.stdout)[0]
    return {
        "reference": reference,
        "image_id": item.get("Id"),
        "repo_digests": sorted(item.get("RepoDigests") or []),
        "os": item.get("Os"),
        "architecture": item.get("Architecture"),
        "created": item.get("Created"),
    }


def git_revision(root: Path) -> str | None:
    try:
        return subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True, timeout=10,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", required=True, type=Path)
    parser.add_argument("--config", action="append", default=[], type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--source-root", type=Path, default=Path.cwd())
    parser.add_argument("--image", default="remnant/trickster:2.2.0-pcf-instrumented")
    parser.add_argument("--origin-image", required=True)
    parser.add_argument("--builder-image", default="golang:1.27.2")
    parser.add_argument("--runtime-image", default="gcr.io/distroless/static-debian12:nonroot")
    parser.add_argument("--origin-builder-image", default="golang:1.22-alpine")
    parser.add_argument("--origin-runtime-image", default="alpine:3.21")
    args = parser.parse_args()

    root = args.source_root.resolve()
    image = inspect(args.image)
    origin = inspect(args.origin_image)
    builder = inspect(args.builder_image)
    runtime = inspect(args.runtime_image)
    origin_builder = inspect(args.origin_builder_image)
    origin_runtime = inspect(args.origin_runtime_image)
    overlay_paths = [
        root / "v4-research/adapters/trickster/Dockerfile.instrumented",
        root / "v4-research/adapters/trickster/instrumentation/apply_instrumentation.py",
        root / "v4-research/adapters/trickster/instrumentation/apply_response_flush.py",
        root / "v4-research/adapters/trickster/instrumentation/remnant_pcf.go",
        root / "v4-research/adapters/trickster/instrumentation/remnant_pcf_socket_test.go",
        root / "v4-research/adapters/trickster-instrumented/verify_pcf_events.py",
    ]
    configs = []
    for path in args.config:
        resolved = path.resolve()
        configs.append({
            "path": str(resolved.relative_to(root)),
            "sha256": sha256(resolved),
            "size_bytes": resolved.stat().st_size,
        })
    overlays = [{
        "path": str(path.relative_to(root)),
        "sha256": sha256(path),
        "size_bytes": path.stat().st_size,
    } for path in overlay_paths]

    if not image.get("image_id", "").startswith("sha256:"):
        raise SystemExit("instrumented image has no content-addressed local image ID")
    base_images = {
        "instrumented_proxy_builder": builder,
        "instrumented_proxy_runtime": runtime,
        "origin_builder": origin_builder,
        "origin_runtime": origin_runtime,
    }
    missing_digests = [
        name for name, item in base_images.items() if not item["repo_digests"]
    ]
    if missing_digests:
        raise SystemExit(
            "base image registry digests were not captured for: "
            + ", ".join(missing_digests)
        )

    manifest = {
        "schema_version": "1.0.0",
        "captured_at_utc": datetime.now(UTC).isoformat(),
        "source": {
            "repository": "https://github.com/trickstercache/trickster",
            "tag": "v2.2.0",
            "commit": "7788e6dbacb461b8da009ed3d403286024c9a4cc",
            "remnant_repository_revision": git_revision(root),
        },
        "instrumentation": {
            "name": "remnant-trickster-pcf-progressive-flush",
            "version": "3",
            "behavior_change_intended": True,
            "behavior_change": "Flush committed PCF response headers at client attachment and flush each PCF body chunk as it becomes available.",
            "files": overlays,
        },
        "scenario": {
            "path": str(args.scenario.resolve().relative_to(root)),
            "sha256": sha256(args.scenario.resolve()),
        },
        "configuration_files": configs,
        "images": {
            "instrumented_proxy": image,
            "origin": origin,
            "local_image_id_is_content_addressed": True,
            "registry_digest_published": bool(image["repo_digests"]),
            "builder": builder,
            "runtime": runtime,
            "origin_builder": origin_builder,
            "origin_runtime": origin_runtime,
        },
        "runtime": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "machine": platform.machine(),
        },
        "claim_limit": (
            "Successful header and per-chunk flush events do not prove full-stream correctness. "
            "That claim still requires clean PCF copy completion and recipient-level response validation."
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote instrumented build provenance to {args.output}")


if __name__ == "__main__":
    main()
