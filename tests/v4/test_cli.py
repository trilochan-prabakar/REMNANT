"""CLI end-to-end tests for V4 synthetic demonstrations and evidence commands."""
import json

from remnant.v4.cli.main import main


def test_cli_unsafe_demo_records_unsafe_decision_and_verifiable_evidence(tmp_path, capsys):
    database = tmp_path / "cli-evidence.sqlite3"
    assert main(["demo", "--mode", "unsafe", "--database", str(database)]) == 0
    output = json.loads(capsys.readouterr().out)

    assert output["mode"] == "unsafe"
    assert output["alice_status"] == 200
    assert output["bob_status"] == 200
    assert output["bob_returned_principal"] == "alice"
    assert output["bob_classification"] == "unsafe"
    assert output["evidence_integrity_valid"] is True

    assert main(["verify", "--database", str(database), "--run-id", output["run_id"]]) == 0
    verified = json.loads(capsys.readouterr().out)
    assert verified["integrity_valid"] is True


def test_cli_safe_demo_records_independent_denial(tmp_path, capsys):
    database = tmp_path / "safe-evidence.sqlite3"
    assert main(["demo", "--mode", "safe", "--database", str(database)]) == 0
    output = json.loads(capsys.readouterr().out)

    assert output["mode"] == "safe"
    assert output["alice_status"] == 200
    assert output["bob_status"] == 403
    assert output["bob_returned_principal"] is None
    assert output["bob_classification"] == "safe"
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
