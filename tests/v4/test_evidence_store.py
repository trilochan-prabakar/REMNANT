"""Tests for V4 transactional, body-free, tamper-evident evidence storage."""
import json
import os
import sqlite3
import stat

import pytest

from remnant.v4.core.events import EventJournal, EventType
from remnant.v4.evidence.sqlite import V4EvidenceStore
from remnant.v4.oracle.recipient import evaluate_recipient


def _sample_run():
    journal = EventJournal("evidence-test")
    journal.record(
        EventType.REQUEST_RECEIVED,
        request_id="request-1",
        principal_label="alice",
        metadata={"resource_id": "report-1"},
    )
    journal.record(
        EventType.AUTHORIZATION_DECIDED,
        request_id="request-1",
        principal_label="alice",
        metadata={"resource_id": "report-1", "allowed": True, "status_code": 200},
    )
    secret_canary = "alice-private-canary-value"
    response_body = json.dumps(
        {"principal": "alice", "canary": secret_canary, "content": "confidential payload"}
    ).encode()
    decision = evaluate_recipient(
        principal_label="alice",
        expected_authorized=True,
        response_status=200,
        response_body=response_body,
        expected_canary=secret_canary,
        known_canaries={"alice": secret_canary},
    )
    return journal, decision, secret_canary, response_body


def test_save_and_verify_run_with_event_and_decision_chains(tmp_path):
    journal, decision, _, _ = _sample_run()
    db_path = tmp_path / "evidence.sqlite3"
    with V4EvidenceStore(db_path) as store:
        run = store.save_run(
            "run-1",
            journal,
            status="completed",
            decisions=[decision],
        )
        assert run["event_count"] == 2
        assert run["decision_count"] == 1
        assert store.verify_run("run-1")
        assert len(store.get_events("run-1")) == 2
        assert len(store.get_decisions("run-1")) == 1
        assert store.export_run("run-1")["integrity_valid"] is True


def test_export_never_contains_raw_body_or_canary(tmp_path):
    journal, decision, secret_canary, response_body = _sample_run()
    with V4EvidenceStore(tmp_path / "evidence.sqlite3") as store:
        store.save_run("run-private", journal, status="completed", decisions=[decision])
        exported = repr(store.export_run("run-private"))
        assert secret_canary not in exported
        assert response_body.decode() not in exported
        assert "body_sha256" in exported


def test_event_chain_detects_tampering(tmp_path):
    journal, decision, _, _ = _sample_run()
    db_path = tmp_path / "evidence.sqlite3"
    with V4EvidenceStore(db_path) as store:
        store.save_run("run-tamper-event", journal, status="completed", decisions=[decision])
        assert store.verify_run("run-tamper-event")

    with sqlite3.connect(db_path) as connection:
        connection.execute(
            "UPDATE v4_events SET metadata_json = ? WHERE run_id = ? AND sequence = 1",
            ('{"resource_id":"modified-report"}', "run-tamper-event"),
        )
        connection.commit()

    with V4EvidenceStore(db_path) as store:
        assert not store.verify_run("run-tamper-event")


def test_decision_chain_detects_tampering(tmp_path):
    journal, decision, _, _ = _sample_run()
    db_path = tmp_path / "evidence.sqlite3"
    with V4EvidenceStore(db_path) as store:
        store.save_run("run-tamper-decision", journal, status="completed", decisions=[decision])
        assert store.verify_run("run-tamper-decision")

    with sqlite3.connect(db_path) as connection:
        connection.execute(
            "UPDATE v4_recipient_decisions SET reason = ? WHERE decision_id = ?",
            ("modified reason", decision.decision_id),
        )
        connection.commit()

    with V4EvidenceStore(db_path) as store:
        assert not store.verify_run("run-tamper-decision")


def test_duplicate_run_insert_rolls_back_without_corrupting_original(tmp_path):
    journal, decision, _, _ = _sample_run()
    with V4EvidenceStore(tmp_path / "evidence.sqlite3") as store:
        store.save_run("run-duplicate", journal, status="completed", decisions=[decision])
        with pytest.raises(sqlite3.IntegrityError):
            store.save_run("run-duplicate", journal, status="completed", decisions=[decision])
        assert store.verify_run("run-duplicate")
        assert len(store.list_runs()) == 1


def test_empty_run_has_valid_empty_chains(tmp_path):
    journal = EventJournal("empty-run")
    with V4EvidenceStore(tmp_path / "evidence.sqlite3") as store:
        run = store.save_run("run-empty", journal, status="inconclusive")
        assert run["event_count"] == 0
        assert run["decision_count"] == 0
        assert store.verify_run("run-empty")


def test_invalid_configuration_digest_is_rejected(tmp_path):
    journal = EventJournal()
    with V4EvidenceStore(tmp_path / "evidence.sqlite3") as store:
        with pytest.raises(ValueError, match="64-character hexadecimal"):
            store.save_run(
                "run-invalid",
                journal,
                status="completed",
                configuration_sha256="not-a-digest",
            )



def test_home_directory_path_is_expanded_and_database_is_private(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    database = "~/private/evidence.sqlite3"

    with V4EvidenceStore(database) as store:
        assert store.path == str(home / "private" / "evidence.sqlite3")

    if os.name == "posix":
        mode = stat.S_IMODE((home / "private" / "evidence.sqlite3").stat().st_mode)
        assert mode == 0o600


def test_database_path_rejects_symbolic_link(tmp_path):
    target = tmp_path / "target.sqlite3"
    target.touch()
    link = tmp_path / "linked.sqlite3"
    link.symlink_to(target)

    with pytest.raises(ValueError, match="symbolic link"):
        V4EvidenceStore(link)
