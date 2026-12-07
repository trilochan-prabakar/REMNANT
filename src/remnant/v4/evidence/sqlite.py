"""Transactional SQLite evidence storage with a per-run event hash chain."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Iterable

from remnant.v4.core.events import EventJournal, ExperimentEvent
from remnant.v4.oracle.recipient import RecipientDecision


_ZERO_HASH = "0" * 64
_SCHEMA_VERSION = 1
_SAFE_RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


def _canonical_json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _event_payload(event: ExperimentEvent, metadata_json: str) -> dict[str, object]:
    return {
        "event_id": event.event_id,
        "experiment_id": event.experiment_id,
        "sequence": event.sequence,
        "event_type": event.event_type.value,
        "occurred_at": event.occurred_at,
        "request_id": event.request_id,
        "principal_label": event.principal_label,
        "metadata_json": metadata_json,
    }


def _hash_event(previous_hash: str, payload: dict[str, object]) -> str:
    encoded = _canonical_json(payload).encode("utf-8")
    return hashlib.sha256(previous_hash.encode("ascii") + b"\n" + encoded).hexdigest()


def _hash_decision(previous_hash: str, payload: dict[str, object]) -> str:
    encoded = _canonical_json(payload).encode("utf-8")
    return hashlib.sha256(previous_hash.encode("ascii") + b"\n" + encoded).hexdigest()


class V4EvidenceStore:
    """V4-only evidence database; does not migrate or modify V1/V2/V3 schemas."""

    def __init__(self, path: str | Path) -> None:
        if not isinstance(path, (str, Path)) or not str(path).strip():
            raise ValueError("database path must be a non-empty string or Path")
        self.path = ":memory:" if str(path) == ":memory:" else str(Path(path).expanduser())
        if self.path != ":memory:":
            database_path = Path(self.path)
            if database_path.is_symlink():
                raise ValueError("database path must not be a symbolic link")
            database_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        self._connection = sqlite3.connect(
            self.path,
            timeout=5.0,
            check_same_thread=False,
            isolation_level=None,
        )
        if self.path != ":memory:" and os.name == "posix":
            os.chmod(self.path, 0o600)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.execute("PRAGMA busy_timeout = 5000")
        self._initialize()

    def _initialize(self) -> None:
        with self._lock:
            version = self._connection.execute("PRAGMA user_version").fetchone()[0]
            if version > _SCHEMA_VERSION:
                raise RuntimeError(
                    f"evidence database schema {version} is newer than supported {_SCHEMA_VERSION}"
                )
            if version == _SCHEMA_VERSION:
                return
            self._connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS v4_runs (
                    run_id TEXT PRIMARY KEY,
                    experiment_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    completed_at TEXT NOT NULL,
                    configuration_sha256 TEXT,
                    event_count INTEGER NOT NULL DEFAULT 0,
                    decision_count INTEGER NOT NULL DEFAULT 0,
                    chain_head TEXT NOT NULL,
                    decision_chain_head TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS v4_events (
                    event_id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL REFERENCES v4_runs(run_id) ON DELETE CASCADE,
                    sequence INTEGER NOT NULL,
                    event_type TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    request_id TEXT,
                    principal_label TEXT,
                    metadata_json TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL,
                    UNIQUE(run_id, sequence)
                );

                CREATE TABLE IF NOT EXISTS v4_recipient_decisions (
                    decision_id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL REFERENCES v4_runs(run_id) ON DELETE CASCADE,
                    principal_label TEXT NOT NULL,
                    classification TEXT NOT NULL,
                    expected_authorized INTEGER,
                    response_status INTEGER,
                    returned_principal TEXT,
                    own_canary_match INTEGER NOT NULL,
                    foreign_canary_match INTEGER NOT NULL,
                    foreign_header_match INTEGER NOT NULL,
                    body_sha256 TEXT,
                    reason TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    decision_hash TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_v4_events_run_sequence
                    ON v4_events(run_id, sequence);
                CREATE INDEX IF NOT EXISTS idx_v4_decisions_run
                    ON v4_recipient_decisions(run_id);
                """
            )
            self._connection.execute(f"PRAGMA user_version = {_SCHEMA_VERSION}")

    def save_run(
        self,
        run_id: str,
        journal: EventJournal,
        *,
        status: str,
        decisions: Iterable[RecipientDecision] = (),
        configuration_sha256: str | None = None,
        started_at: str | None = None,
        completed_at: str | None = None,
    ) -> dict[str, object]:
        if not isinstance(run_id, str) or not _SAFE_RUN_ID.fullmatch(run_id):
            raise ValueError("run_id must be a safe 1-128 character label")
        if not isinstance(journal, EventJournal):
            raise TypeError("journal must be an EventJournal")
        if not isinstance(status, str) or status not in {
            "passed", "failed", "error", "inconclusive", "completed"
        }:
            raise ValueError("unsupported run status")
        if configuration_sha256 is not None and (
            not isinstance(configuration_sha256, str)
            or len(configuration_sha256) != 64
            or any(char not in "0123456789abcdef" for char in configuration_sha256.lower())
        ):
            raise ValueError("configuration_sha256 must be a 64-character hexadecimal digest")
        started_at = started_at or datetime.now(timezone.utc).isoformat()
        completed_at = completed_at or datetime.now(timezone.utc).isoformat()
        if not isinstance(started_at, str) or not started_at.strip():
            raise ValueError("started_at must be a non-empty string")
        if not isinstance(completed_at, str) or not completed_at.strip():
            raise ValueError("completed_at must be a non-empty string")

        events = journal.snapshot()
        if any(event.experiment_id != journal.experiment_id for event in events):
            raise ValueError("journal contains an event from a different experiment")
        if tuple(event.sequence for event in events) != tuple(range(1, len(events) + 1)):
            raise ValueError("event sequence must be contiguous and start at one")
        decisions = tuple(decisions)
        if any(not isinstance(item, RecipientDecision) for item in decisions):
            raise TypeError("decisions must contain only RecipientDecision objects")
        if len({item.decision_id for item in decisions}) != len(decisions):
            raise ValueError("recipient decision IDs must be unique within a run")

        previous_hash = _ZERO_HASH
        event_rows: list[tuple[object, ...]] = []
        for event in events:
            metadata_json = _canonical_json(dict(event.metadata))
            payload = _event_payload(event, metadata_json)
            event_hash = _hash_event(previous_hash, payload)
            event_rows.append(
                (
                    event.event_id,
                    run_id,
                    event.sequence,
                    event.event_type.value,
                    event.occurred_at,
                    event.request_id,
                    event.principal_label,
                    metadata_json,
                    previous_hash,
                    event_hash,
                )
            )
            previous_hash = event_hash

        previous_decision_hash = _ZERO_HASH
        decision_rows: list[tuple[object, ...]] = []
        for item in decisions:
            decision_payload = {
                "decision_id": item.decision_id,
                "principal_label": item.principal_label,
                "classification": item.classification.value,
                "expected_authorized": item.expected_authorized,
                "response_status": item.response_status,
                "returned_principal": item.returned_principal,
                "own_canary_match": item.own_canary_match,
                "foreign_canary_match": item.foreign_canary_match,
                "foreign_header_match": item.foreign_header_match,
                "body_sha256": item.body_sha256,
                "reason": item.reason,
            }
            decision_hash = _hash_decision(previous_decision_hash, decision_payload)
            decision_rows.append(
                (
                    item.decision_id,
                    run_id,
                    item.principal_label,
                    item.classification.value,
                    None if item.expected_authorized is None else int(item.expected_authorized),
                    item.response_status,
                    item.returned_principal,
                    int(item.own_canary_match),
                    int(item.foreign_canary_match),
                    int(item.foreign_header_match),
                    item.body_sha256,
                    item.reason,
                    previous_decision_hash,
                    decision_hash,
                )
            )
            previous_decision_hash = decision_hash

        with self._lock:
            cursor = self._connection.cursor()
            try:
                cursor.execute("BEGIN IMMEDIATE")
                cursor.execute(
                    """
                    INSERT INTO v4_runs (
                        run_id, experiment_id, status, started_at, completed_at,
                        configuration_sha256, event_count, decision_count, chain_head, decision_chain_head
                    ) VALUES (?, ?, ?, ?, ?, ?, 0, 0, ?, ?)
                    """,
                    (
                        run_id,
                        journal.experiment_id,
                        status,
                        started_at,
                        completed_at,
                        configuration_sha256,
                        _ZERO_HASH,
                        _ZERO_HASH,
                    ),
                )
                cursor.executemany(
                    """
                    INSERT INTO v4_events (
                        event_id, run_id, sequence, event_type, occurred_at,
                        request_id, principal_label, metadata_json, previous_hash, event_hash
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    event_rows,
                )
                cursor.executemany(
                    """
                    INSERT INTO v4_recipient_decisions (
                        decision_id, run_id, principal_label, classification,
                        expected_authorized, response_status, returned_principal,
                        own_canary_match, foreign_canary_match, foreign_header_match,
                        body_sha256, reason, previous_hash, decision_hash
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    decision_rows,
                )
                cursor.execute(
                    """
                    UPDATE v4_runs
                    SET event_count = ?, decision_count = ?, chain_head = ?, decision_chain_head = ?
                    WHERE run_id = ?
                    """,
                    (len(event_rows), len(decision_rows), previous_hash, previous_decision_hash, run_id),
                )
                cursor.execute("COMMIT")
            except Exception:
                if self._connection.in_transaction:
                    cursor.execute("ROLLBACK")
                raise
            finally:
                cursor.close()

        return self.get_run(run_id)

    def get_run(self, run_id: str) -> dict[str, object]:
        with self._lock:
            row = self._connection.execute(
                "SELECT * FROM v4_runs WHERE run_id = ?", (run_id,)
            ).fetchone()
        if row is None:
            raise KeyError(f"run {run_id!r} was not found")
        return dict(row)

    def list_runs(self, *, limit: int = 100) -> tuple[dict[str, object], ...]:
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("limit must be an integer between 1 and 1000")
        with self._lock:
            rows = self._connection.execute(
                "SELECT * FROM v4_runs ORDER BY rowid DESC LIMIT ?", (limit,)
            ).fetchall()
        return tuple(dict(row) for row in rows)

    def get_events(self, run_id: str) -> tuple[dict[str, object], ...]:
        with self._lock:
            rows = self._connection.execute(
                "SELECT * FROM v4_events WHERE run_id = ? ORDER BY sequence",
                (run_id,),
            ).fetchall()
        return tuple(dict(row) for row in rows)

    def get_decisions(self, run_id: str) -> tuple[dict[str, object], ...]:
        with self._lock:
            rows = self._connection.execute(
                "SELECT * FROM v4_recipient_decisions WHERE run_id = ? ORDER BY rowid",
                (run_id,),
            ).fetchall()
        return tuple(dict(row) for row in rows)

    def verify_run(self, run_id: str) -> bool:
        run = self.get_run(run_id)
        events = self.get_events(run_id)
        previous_hash = _ZERO_HASH
        if len(events) != run["event_count"]:
            return False
        for expected_sequence, event in enumerate(events, start=1):
            if event["sequence"] != expected_sequence:
                return False
            if event["previous_hash"] != previous_hash:
                return False
            try:
                json.loads(event["metadata_json"])
            except (json.JSONDecodeError, TypeError):
                return False
            payload = {
                "event_id": event["event_id"],
                "experiment_id": run["experiment_id"],
                "sequence": event["sequence"],
                "event_type": event["event_type"],
                "occurred_at": event["occurred_at"],
                "request_id": event["request_id"],
                "principal_label": event["principal_label"],
                "metadata_json": event["metadata_json"],
            }
            calculated = _hash_event(previous_hash, payload)
            if calculated != event["event_hash"]:
                return False
            previous_hash = calculated
        if previous_hash != run["chain_head"]:
            return False

        decisions = self.get_decisions(run_id)
        if len(decisions) != run["decision_count"]:
            return False
        previous_decision_hash = _ZERO_HASH
        for item in decisions:
            if item["previous_hash"] != previous_decision_hash:
                return False
            payload = {
                "decision_id": item["decision_id"],
                "principal_label": item["principal_label"],
                "classification": item["classification"],
                "expected_authorized": (
                    None if item["expected_authorized"] is None
                    else bool(item["expected_authorized"])
                ),
                "response_status": item["response_status"],
                "returned_principal": item["returned_principal"],
                "own_canary_match": bool(item["own_canary_match"]),
                "foreign_canary_match": bool(item["foreign_canary_match"]),
                "foreign_header_match": bool(item["foreign_header_match"]),
                "body_sha256": item["body_sha256"],
                "reason": item["reason"],
            }
            calculated = _hash_decision(previous_decision_hash, payload)
            if calculated != item["decision_hash"]:
                return False
            previous_decision_hash = calculated
        return previous_decision_hash == run["decision_chain_head"]

    def export_run(self, run_id: str) -> dict[str, object]:
        """Return a body-free JSON-compatible export for review or reporting."""
        return {
            "run": self.get_run(run_id),
            "events": self.get_events(run_id),
            "recipient_decisions": self.get_decisions(run_id),
            "integrity_valid": self.verify_run(run_id),
        }

    def close(self) -> None:
        with self._lock:
            self._connection.close()

    def __enter__(self) -> "V4EvidenceStore":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()
