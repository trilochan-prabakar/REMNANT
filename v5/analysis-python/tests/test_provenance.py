from __future__ import annotations

import json
import subprocess
from pathlib import Path

from remnant_analysis.provenance import build_manifest, inspect_image, sha256_file


def test_sha256_file_hashes_exact_bytes(tmp_path: Path) -> None:
    sample = tmp_path / "scenario.yaml"
    sample.write_bytes(b"scenario: test\n")
    assert sha256_file(sample) == "7bce3a5502d78c7d9745021b1fdcb1b658ccf26578bff9674813663d3446336b"


def test_inspect_image_keeps_registry_digest_distinct_from_image_id(monkeypatch) -> None:
    payload = [{
        "Id": "sha256:local-image-id",
        "RepoDigests": ["example/proxy@sha256:registry-digest"],
        "Os": "linux",
        "Architecture": "amd64",
        "Created": "2026-12-08T00:00:00Z",
    }]

    def fake_run(*args, **kwargs):
        return subprocess.CompletedProcess(args[0], 0, json.dumps(payload), "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = inspect_image("example/proxy:1.0")
    assert result["image_id"] == "sha256:local-image-id"
    assert result["repo_digests"] == ["example/proxy@sha256:registry-digest"]
    assert result["immutable_registry_digest_captured"] is True


def test_inspect_image_marks_missing_repo_digest(monkeypatch) -> None:
    payload = [{"Id": "sha256:local-only", "RepoDigests": [], "Os": "linux", "Architecture": "arm64"}]

    def fake_run(*args, **kwargs):
        return subprocess.CompletedProcess(args[0], 0, json.dumps(payload), "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = inspect_image("local:tag")
    assert result["immutable_registry_digest_captured"] is False
    assert result["image_id"] == "sha256:local-only"


def test_build_manifest_hashes_scenario_and_configs(tmp_path: Path, monkeypatch) -> None:
    scenario = tmp_path / "scenario.yaml"
    config = tmp_path / "proxy.conf"
    scenario.write_text("scenario: demo\n", encoding="utf-8")
    config.write_text("cache: on\n", encoding="utf-8")
    monkeypatch.setattr("remnant_analysis.provenance.git_revision", lambda _: "abc123")
    manifest = build_manifest(scenario, [config], [], None, tmp_path, "0.1.0")
    assert manifest["source"]["git_revision"] == "abc123"
    assert manifest["scenario"]["sha256"] == sha256_file(scenario)
    assert manifest["configuration_files"][0]["sha256"] == sha256_file(config)
    assert manifest["runner"]["version"] == "0.1.0"
    assert manifest["images"]["origin"] is None
