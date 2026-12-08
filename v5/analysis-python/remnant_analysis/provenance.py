"""Capture reproducibility provenance for a REMNANT V5 experiment campaign.

The utility records observed Docker image metadata and hashes local inputs.
It never substitutes a mutable tag or local image ID for a registry digest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_revision(root: Path) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() or None


def inspect_image(reference: str) -> dict[str, Any]:
    """Return Docker-observed metadata; fail rather than inventing a digest."""
    result = subprocess.run(
        ["docker", "image", "inspect", reference],
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    records = json.loads(result.stdout)
    if not isinstance(records, list) or not records:
        raise ValueError(f"Docker returned no inspection record for {reference}")
    item = records[0]
    repo_digests = sorted(item.get("RepoDigests") or [])
    return {
        "requested_reference": reference,
        "image_id": item.get("Id"),
        "repo_digests": repo_digests,
        "immutable_registry_digest_captured": bool(repo_digests),
        "os": item.get("Os"),
        "architecture": item.get("Architecture"),
        "created": item.get("Created"),
    }


def build_manifest(
    scenario: Path,
    configs: list[Path],
    proxy_images: list[str],
    origin_image: str | None,
    root: Path,
    runner_version: str,
) -> dict[str, Any]:
    scenario = scenario.resolve()
    root = root.resolve()
    config_records = []
    for path in configs:
        resolved = path.resolve()
        config_records.append({
            "path": str(resolved.relative_to(root)) if resolved.is_relative_to(root) else str(resolved),
            "sha256": sha256_file(resolved),
            "size_bytes": resolved.stat().st_size,
        })
    images = {
        "proxies": [inspect_image(reference) for reference in proxy_images],
        "origin": inspect_image(origin_image) if origin_image else None,
    }
    return {
        "manifest_schema_version": "1.0.0",
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": {"git_revision": git_revision(root), "root": str(root)},
        "scenario": {
            "path": str(scenario.relative_to(root)) if scenario.is_relative_to(root) else str(scenario),
            "sha256": sha256_file(scenario),
            "size_bytes": scenario.stat().st_size,
        },
        "configuration_files": config_records,
        "images": images,
        "runtime": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "machine": platform.machine(),
            "system": platform.system(),
        },
        "runner": {"version": runner_version},
        "limitations": [
            "Docker image inspection reflects the local daemon and selected platform.",
            "RepoDigests may be absent; image_id is not represented as a registry digest.",
            "This manifest does not prove proxy-internal request attachment.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", required=True, type=Path)
    parser.add_argument("--config", action="append", default=[], type=Path)
    parser.add_argument("--proxy-image", action="append", default=[])
    parser.add_argument("--origin-image")
    parser.add_argument("--source-root", type=Path, default=Path.cwd())
    parser.add_argument("--runner-version", default="unknown")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    manifest = build_manifest(
        args.scenario, args.config, args.proxy_image, args.origin_image,
        args.source_root, args.runner_version,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\\n",
        encoding="utf-8",
    )
    print(f"wrote provenance manifest to {args.output}")


if __name__ == "__main__":
    main()
