"""Tests for V4 event journal invariants."""
import pytest

from remnant.v4.core.events import EventJournal, EventType


def test_journal_assigns_monotonic_sequence_and_unique_ids():
    journal = EventJournal("test-run")
    first = journal.record(EventType.EXPERIMENT_STARTED)
    second = journal.record(EventType.REQUEST_RECEIVED, request_id="request-1")

    assert first.sequence == 1
    assert second.sequence == 2
    assert first.event_id != second.event_id
    assert second.experiment_id == "test-run"
    assert journal.snapshot() == (first, second)


def test_journal_rejects_sensitive_metadata_keys():
    journal = EventJournal()
    with pytest.raises(ValueError, match="sensitive metadata"):
        journal.record(EventType.REQUEST_RECEIVED, metadata={"authorization": "Bearer secret"})


def test_journal_rejects_nested_or_non_scalar_metadata():
    journal = EventJournal()
    with pytest.raises(TypeError, match="scalar"):
        journal.record(EventType.REQUEST_RECEIVED, metadata={"resource_id": ["alice", "bob"]})


def test_event_records_are_immutable():
    journal = EventJournal()
    event = journal.record(EventType.EXPERIMENT_STARTED)
    with pytest.raises((AttributeError, TypeError)):
        event.sequence = 99


def test_journal_rejects_unapproved_metadata_fields():
    journal = EventJournal()
    with pytest.raises(ValueError, match="approved evidence schema"):
        journal.record(EventType.REQUEST_RECEIVED, metadata={"note": "free-form data"})
