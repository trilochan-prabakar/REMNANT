"""Tests for deterministic multi-participant scheduling barriers."""
import asyncio

import pytest

from remnant.v4.core.events import EventJournal
from remnant.v4.scheduler.barriers import BarrierAborted, BarrierNotReached
from remnant.v4.scheduler.cohort import CohortBarrier


def test_cohort_waits_for_all_principals_then_releases_together():
    async def scenario():
        journal = EventJournal()
        barrier = CohortBarrier("leader-and-follower", ["alice", "bob"], journal=journal)
        alice = asyncio.create_task(barrier.arrive("alice", timeout=1))
        bob = asyncio.create_task(barrier.arrive("bob", timeout=1))

        await barrier.wait_for_all(timeout=1)
        assert barrier.snapshot().arrived_participants == ("alice", "bob")
        assert not alice.done()
        assert not bob.done()

        barrier.release()
        await asyncio.gather(alice, bob)
        assert barrier.snapshot().released
        reached = [e for e in journal.snapshot() if e.event_type.value == "scheduler.barrier_reached"]
        assert {e.principal_label for e in reached} == {"alice", "bob"}

    asyncio.run(scenario())


def test_cohort_cannot_release_until_everyone_arrives():
    async def scenario():
        barrier = CohortBarrier("two-party", ["alice", "bob"])
        alice = asyncio.create_task(barrier.arrive("alice", timeout=1))
        await asyncio.sleep(0)
        with pytest.raises(BarrierNotReached):
            barrier.release()
        barrier.abort("test complete")
        with pytest.raises(BarrierAborted):
            await alice

    asyncio.run(scenario())


def test_cohort_rejects_unknown_and_duplicate_participants():
    async def scenario():
        barrier = CohortBarrier("two-party", ["alice", "bob"])
        with pytest.raises(ValueError, match="unknown participant"):
            await barrier.arrive("mallory")
        alice = asyncio.create_task(barrier.arrive("alice", timeout=1))
        await asyncio.sleep(0)
        with pytest.raises(ValueError, match="more than once"):
            await barrier.arrive("alice")
        barrier.abort("test complete")
        with pytest.raises(BarrierAborted):
            await alice

    asyncio.run(scenario())


def test_cohort_timeout_aborts_and_unblocks_all_waiters():
    async def scenario():
        barrier = CohortBarrier("timeout", ["alice", "bob"])
        alice = asyncio.create_task(barrier.arrive("alice", timeout=0.02))
        with pytest.raises(TimeoutError, match="barrier 'timeout'"):
            await alice
        assert barrier.snapshot().aborted

    asyncio.run(scenario())


def test_cohort_wait_for_all_timeout_aborts_waiting_participants():
    async def scenario():
        barrier = CohortBarrier("arrival-timeout", ["alice", "bob"])
        alice = asyncio.create_task(barrier.arrive("alice", timeout=1))
        with pytest.raises(TimeoutError, match="participants"):
            await barrier.wait_for_all(timeout=0.02)
        with pytest.raises(BarrierAborted):
            await alice

    asyncio.run(scenario())
