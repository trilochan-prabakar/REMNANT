"""Tests for V4 event barriers."""
import asyncio

import pytest

from remnant.v4.scheduler.barriers import (
    AsyncBarrier,
    BarrierAborted,
    BarrierAlreadyReleased,
    BarrierNotReached,
)


def test_barrier_waits_for_explicit_release():
    async def scenario():
        barrier = AsyncBarrier("leader-upstream-observed")
        waiter = asyncio.create_task(barrier.checkpoint(timeout=1))
        await barrier.wait_until_reached(timeout=1)
        assert barrier.snapshot().reached
        assert not barrier.snapshot().released
        barrier.release()
        await waiter
        assert barrier.snapshot().released

    asyncio.run(scenario())


def test_barrier_timeout_is_explicit():
    async def scenario():
        barrier = AsyncBarrier("never-released")
        with pytest.raises(TimeoutError, match="never-released"):
            await barrier.checkpoint(timeout=0.01)

    asyncio.run(scenario())


def test_abort_unblocks_waiter_and_is_observable():
    async def scenario():
        barrier = AsyncBarrier("abort-me")
        waiter = asyncio.create_task(barrier.checkpoint(timeout=1))
        await barrier.wait_until_reached(timeout=1)
        barrier.abort("fixture failed")
        with pytest.raises(BarrierAborted, match="fixture failed"):
            await waiter
        assert barrier.snapshot().aborted

    asyncio.run(scenario())


def test_barrier_is_one_shot():
    async def scenario():
        barrier = AsyncBarrier("once")
        waiter = asyncio.create_task(barrier.checkpoint(timeout=1))
        await barrier.wait_until_reached(timeout=1)
        barrier.release()
        await waiter
        with pytest.raises(BarrierAlreadyReleased):
            barrier.release()

    asyncio.run(scenario())


def test_barrier_cannot_be_released_before_participant_arrives():
    barrier = AsyncBarrier("arrival-required")
    with pytest.raises(BarrierNotReached):
        barrier.release()



def test_abort_unblocks_controller_waiting_for_arrival():
    async def scenario():
        barrier = AsyncBarrier("abort-before-arrival")
        waiter = asyncio.create_task(barrier.wait_until_reached(timeout=1))
        barrier.abort("experiment cancelled")
        with pytest.raises(BarrierAborted, match="experiment cancelled"):
            await waiter

    asyncio.run(scenario())



@pytest.mark.parametrize("timeout", [float("nan"), float("inf"), float("-inf")])
def test_barrier_rejects_non_finite_wait_timeouts(timeout):
    async def scenario():
        barrier = AsyncBarrier("finite-timeout")
        with pytest.raises(ValueError, match="positive number"):
            await barrier.wait_until_reached(timeout=timeout)

    asyncio.run(scenario())


def test_repeated_abort_preserves_original_reason():
    barrier = AsyncBarrier("idempotent-abort")
    barrier.abort("first reason")
    barrier.abort("second reason")
    with pytest.raises(BarrierAborted, match="first reason"):
        asyncio.run(barrier.checkpoint(timeout=1))
