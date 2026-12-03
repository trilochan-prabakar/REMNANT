"""Tests for the named multi-phase scheduler."""
import asyncio

import pytest

from remnant.v4.core.events import EventJournal
from remnant.v4.scheduler.barriers import BarrierAborted
from remnant.v4.scheduler.phase_scheduler import PhaseScheduler


def test_scheduler_coordinates_multiple_named_phases():
    async def scenario():
        journal = EventJournal()
        scheduler = PhaseScheduler(journal)
        leader = scheduler.register_phase("leader-in-flight", ["alice", "leader-observer"])
        followers = scheduler.register_phase("followers-joined", ["bob", "carol"])

        alice = asyncio.create_task(leader.arrive("alice", timeout=1))
        observer = asyncio.create_task(leader.arrive("leader-observer", timeout=1))
        await scheduler.wait_for_phase("leader-in-flight", timeout=1)
        scheduler.release_phase("leader-in-flight")
        await asyncio.gather(alice, observer)

        bob = asyncio.create_task(followers.arrive("bob", timeout=1))
        carol = asyncio.create_task(followers.arrive("carol", timeout=1))
        await scheduler.wait_for_phase("followers-joined", timeout=1)
        scheduler.release_phase("followers-joined")
        await asyncio.gather(bob, carol)

        assert [item.name for item in scheduler.snapshots()] == [
            "followers-joined",
            "leader-in-flight",
        ]
        assert len(journal.snapshot()) >= 7

    asyncio.run(scenario())


def test_scheduler_rejects_duplicate_and_unknown_phases():
    scheduler = PhaseScheduler()
    scheduler.register_phase("one", ["alice", "bob"])
    with pytest.raises(ValueError, match="already registered"):
        scheduler.register_phase("one", ["alice", "bob"])
    with pytest.raises(KeyError, match="not registered"):
        scheduler.get_phase("missing")


def test_abort_all_unblocks_unreleased_phases():
    async def scenario():
        scheduler = PhaseScheduler()
        barrier = scheduler.register_phase("waiting", ["alice", "bob"])
        alice = asyncio.create_task(barrier.arrive("alice", timeout=1))
        await asyncio.sleep(0)
        scheduler.abort_all("cancelled")
        with pytest.raises(BarrierAborted):
            await alice
        assert scheduler.snapshots()[0].aborted

    asyncio.run(scenario())
