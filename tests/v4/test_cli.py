"""CLI end-to-end tests for V4 synthetic demonstrations and evidence commands."""
import json
import os
import stat

import pytest

from remnant.v4.cli.main import main


def test_cli_unsafe_demo_records_unsafe_decision_and_verifiable_evidence(tmp_path, capsys):
    database = tmp_path / "cli-evidence.sqlite3"
    assert main(["demo", "--mode", "unsafe", "--database", str(database)]) == 0
    output = json.loads(capsys.readouterr().out)

    assert output["mode"] == "unsafe"
    assert output["leader_status"] == 200
    assert output["follower_status"] == 200
    assert output["follower_returned_principal"] == "alice"
    assert output["follower_classification"] == "unsafe"
    assert output["evidence_integrity_valid"] is True

    assert main(["verify", "--database", str(database), "--run-id", output["run_id"]]) == 0
    verified = json.loads(capsys.readouterr().out)
    assert verified["integrity_valid"] is True


def test_cli_safe_demo_records_independent_denial(tmp_path, capsys):
    database = tmp_path / "safe-evidence.sqlite3"
    assert main(["demo", "--mode", "safe", "--database", str(database)]) == 0
    output = json.loads(capsys.readouterr().out)

    assert output["mode"] == "safe"
    assert output["leader_status"] == 200
    assert output["follower_status"] == 403
    assert output["follower_returned_principal"] is None  # denial response carries no principal representation
    assert output["follower_classification"] == "safe"
    assert output["evidence_integrity_valid"] is True


def test_cli_list_and_export_are_body_free(tmp_path, capsys):
    database = tmp_path / "evidence.sqlite3"
    assert main(["demo", "--mode", "unsafe", "--database", str(database)]) == 0
    demo = json.loads(capsys.readouterr().out)

    assert main(["list", "--database", str(database)]) == 0
    listed = json.loads(capsys.readouterr().out)
    assert len(listed) == 1
    assert listed[0]["run_id"] == demo["run_id"]

    export_path = tmp_path / "export.json"
    assert main(
        [
            "export",
            "--database",
            str(database),
            "--run-id",
            demo["run_id"],
            "--output",
            str(export_path),
        ]
    ) == 0
    exported = json.loads(export_path.read_text(encoding="utf-8"))
    assert exported["integrity_valid"] is True
    assert "recipient_decisions" in exported
    assert '"canary":' not in repr(exported)
    assert "synthetic-content:cli-demo-report:v1" not in repr(exported)



def test_cli_validates_and_fingerprints_yaml_config(tmp_path, capsys):
    config_path = tmp_path / "experiment.yml"
    config_path.write_text(
        """
schema_version: 1
experiment:
  id: cli-config
  name: CLI config validation
resource:
  id: report-1
coalescing:
  key_mode: principal_resource
schedule:
  timeout_seconds: 3
principals:
  - label: alice
    credential_state: valid
    result_state: fresh
    resources: [report-1]
  - label: bob
    credential_state: valid
    result_state: cached
    resources: [report-1]
""",
        encoding="utf-8",
    )
    assert main(["validate-config", "--path", str(config_path)]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["experiment_id"] == "cli-config"
    assert output["key_mode"] == "principal_resource"
    assert len(output["configuration_sha256"]) == 64



def test_cli_runs_two_principal_yaml_experiment(tmp_path, capsys):
    config_path = tmp_path / "experiment.yml"
    config_path.write_text(
        """
schema_version: 1
experiment:
  id: cli-run-config
  name: Config-driven follower revocation
resource:
  id: report-1
coalescing:
  key_mode: resource_only
schedule:
  timeout_seconds: 2
principals:
  - label: alice
    credential_state: valid
    result_state: fresh
    resources: [report-1]
  - label: bob
    credential_state: valid
    result_state: cached
    resources: [report-1]
""",
        encoding="utf-8",
    )
    database = tmp_path / "config-run.sqlite3"
    assert main(
        ["demo", "--config", str(config_path), "--database", str(database)]
    ) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["mode"] == "unsafe"
    assert output["leader_principal"] == "alice"
    assert output["follower_principal"] == "bob"
    assert output["follower_classification"] == "unsafe"
    assert output["evidence_integrity_valid"] is True



def test_cli_export_file_is_private_and_symlink_targets_are_rejected(tmp_path, capsys):
    database = tmp_path / "evidence.sqlite3"
    assert main(["demo", "--mode", "safe", "--database", str(database)]) == 0
    demo = json.loads(capsys.readouterr().out)

    export_path = tmp_path / "private-export.json"
    assert main([
        "export", "--database", str(database), "--run-id", demo["run_id"],
        "--output", str(export_path),
    ]) == 0
    if os.name == "posix":
        assert stat.S_IMODE(export_path.stat().st_mode) == 0o600

    target = tmp_path / "existing-target.json"
    target.write_text("leave-this-file-unchanged", encoding="utf-8")
    link = tmp_path / "export-link.json"
    link.symlink_to(target)
    assert main([
        "export", "--database", str(database), "--run-id", demo["run_id"],
        "--output", str(link),
    ]) == 2
    assert "symbolic link" in capsys.readouterr().err
    assert target.read_text(encoding="utf-8") == "leave-this-file-unchanged"



def test_cli_malformed_config_does_not_echo_sensitive_text_or_traceback(tmp_path, capsys):
    marker = "SYNTHETIC_SECRET_SHOULD_NOT_APPEAR"
    config_path = tmp_path / "malformed.yml"
    config_path.write_text(f"schema_version: [{marker}\n", encoding="utf-8")

    assert main(["validate-config", "--path", str(config_path)]) == 2
    error = capsys.readouterr().err
    assert marker not in error
    assert "Traceback" not in error
    assert "invalid YAML syntax" in error
