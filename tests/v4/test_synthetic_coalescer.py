"""Integration tests for the controlled synthetic coalescer."""
import asyncio
import json

import httpx

from remnant.v4.core.events import EventJournal
from remnant.v4.origin.lab import OriginLab
from remnant.v4.oracle.recipient import OracleClassification, evaluate_recipient
from remnant.v4.adapters.synthetic import CoalescingKeyMode, SyntheticCoalescer
from remnant.v4.scheduler.barriers import AsyncBarrier
from remnant.v4.scheduler.cohort import CohortBarrier


def test_resource_only_coalescing_replays_leader_response_to_foreign_principal():
    async def scenario():
        lab = OriginLab()
        lab.grant("alice", "sensitive-report")
        origin_transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(
            transport=origin_transport, base_url="http://origin.test"
        ) as origin:
            gate = AsyncBarrier("hold-leader-before-origin-authorization")
            lab.attach_barrier("sensitive-report", gate)
            coalescer = SyntheticCoalescer(
                origin_client=origin,
                key_mode=CoalescingKeyMode.RESOURCE_ONLY,
            )
            proxy_transport = httpx.ASGITransport(app=coalescer.create_app())
            async with httpx.AsyncClient(
                transport=proxy_transport, base_url="http://proxy.test"
            ) as proxy:
                alice_task = asyncio.create_task(
                    proxy.get(
                        "/resource/sensitive-report",
                        headers={"X-REMNANT-PRINCIPAL": "alice"},
                    )
                )
                await gate.wait_until_reached(timeout=1)
                bob_task = asyncio.create_task(
                    proxy.get(
                        "/resource/sensitive-report",
                        headers={"X-REMNANT-PRINCIPAL": "bob"},
                    )
                )
                await coalescer.wait_for_followers(
                    "sensitive-report", "alice", count=1, timeout=1
                )
                gate.release()
                alice_response, bob_response = await asyncio.gather(alice_task, bob_task)

        assert alice_response.status_code == 200
        assert bob_response.status_code == 200
        alice_body = alice_response.json()
        bob_body = bob_response.json()
        assert bob_body["principal"] == "alice"
        assert bob_body["canary"] == lab.canary_for("alice", "sensitive-report")
        assert len(lab.observations()) == 1

        bob_decision = evaluate_recipient(
            principal_label="bob",
            expected_authorized=False,
            response_status=bob_response.status_code,
            response_body=bob_response.content,
            known_canaries={
                "alice": lab.canary_for("alice", "sensitive-report"),
                "bob": lab.canary_for("bob", "sensitive-report"),
            },
        )
        assert bob_decision.classification is OracleClassification.UNSAFE

        events = coalescer.journal.snapshot()
        assert sum(e.event_type.value == "coalescing.leader_started" for e in events) == 1
        assert sum(e.event_type.value == "coalescing.follower_joined" for e in events) == 1
        assert sum(e.event_type.value == "coalescing.flight_completed" for e in events) == 1

    asyncio.run(scenario())


def test_principal_resource_keying_keeps_each_principal_on_own_origin_decision():
    async def scenario():
        journal = EventJournal()
        lab = OriginLab(journal=journal)
        lab.grant("alice", "sensitive-report")
        origin_transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(
            transport=origin_transport, base_url="http://origin.test"
        ) as origin:
            gate = CohortBarrier(
                "hold-both-principals-at-origin",
                ["alice", "bob"],
                journal=journal,
            )
            lab.attach_barrier("sensitive-report", gate)
            coalescer = SyntheticCoalescer(
                origin_client=origin,
                key_mode=CoalescingKeyMode.PRINCIPAL_RESOURCE,
            )
            proxy_transport = httpx.ASGITransport(app=coalescer.create_app())
            async with httpx.AsyncClient(
                transport=proxy_transport, base_url="http://proxy.test"
            ) as proxy:
                alice_task = asyncio.create_task(
                    proxy.get(
                        "/resource/sensitive-report",
                        headers={"X-REMNANT-PRINCIPAL": "alice"},
                    )
                )
                bob_task = asyncio.create_task(
                    proxy.get(
                        "/resource/sensitive-report",
                        headers={"X-REMNANT-PRINCIPAL": "bob"},
                    )
                )
                await gate.wait_for_all(timeout=1)
                gate.release()
                alice_response, bob_response = await asyncio.gather(alice_task, bob_task)

        assert alice_response.status_code == 200
        assert bob_response.status_code == 403
        assert alice_response.json()["principal"] == "alice"
        assert len(lab.observations()) == 2

        bob_decision = evaluate_recipient(
            principal_label="bob",
            expected_authorized=False,
            response_status=bob_response.status_code,
            response_body=bob_response.content,
            known_canaries={
                "alice": lab.canary_for("alice", "sensitive-report"),
                "bob": lab.canary_for("bob", "sensitive-report"),
            },
        )
        assert bob_decision.classification is OracleClassification.SAFE

        events = coalescer.journal.snapshot()
        assert sum(e.event_type.value == "coalescing.leader_started" for e in events) == 2
        assert sum(e.event_type.value == "coalescing.follower_joined" for e in events) == 0

    asyncio.run(scenario())


def test_coalescer_rejects_unsafe_resource_identifiers():
    async def scenario():
        async with httpx.AsyncClient(base_url="http://origin.test") as origin:
            coalescer = SyntheticCoalescer(origin_client=origin)
            try:
                await coalescer.handle_request("../etc/passwd", "alice")
            except ValueError as exc:
                assert "path-safe" in str(exc)
            else:
                raise AssertionError("unsafe resource identifier was accepted")

    asyncio.run(scenario())


def test_response_snapshot_does_not_persist_in_event_metadata():
    async def scenario():
        journal = EventJournal()
        lab = OriginLab()
        lab.grant("alice", "private-report")
        origin_transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(
            transport=origin_transport, base_url="http://origin.test"
        ) as origin:
            coalescer = SyntheticCoalescer(origin_client=origin, journal=journal)
            proxy_transport = httpx.ASGITransport(app=coalescer.create_app())
            async with httpx.AsyncClient(
                transport=proxy_transport, base_url="http://proxy.test"
            ) as proxy:
                response = await proxy.get(
                    "/resource/private-report",
                    headers={"X-REMNANT-PRINCIPAL": "alice"},
                )
        assert response.status_code == 200
        metadata_text = repr([event.metadata for event in journal.snapshot()])
        assert lab.canary_for("alice", "private-report") not in metadata_text

    asyncio.run(scenario())



def test_cancelled_follower_does_not_cancel_shared_flight_for_other_waiters():
    async def scenario():
        lab = OriginLab()
        lab.grant("alice", "cancel-report")
        origin_transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(
            transport=origin_transport, base_url="http://origin.test"
        ) as origin:
            gate = AsyncBarrier("hold-shared-flight")
            lab.attach_barrier("cancel-report", gate)
            coalescer = SyntheticCoalescer(origin_client=origin)
            proxy_transport = httpx.ASGITransport(app=coalescer.create_app())
            async with httpx.AsyncClient(
                transport=proxy_transport, base_url="http://proxy.test"
            ) as proxy:
                leader = asyncio.create_task(
                    proxy.get("/resource/cancel-report", headers={"X-REMNANT-PRINCIPAL": "alice"})
                )
                await gate.wait_until_reached(timeout=1)
                cancelled_follower = asyncio.create_task(
                    proxy.get("/resource/cancel-report", headers={"X-REMNANT-PRINCIPAL": "bob"})
                )
                surviving_follower = asyncio.create_task(
                    proxy.get("/resource/cancel-report", headers={"X-REMNANT-PRINCIPAL": "carol"})
                )
                await coalescer.wait_for_followers("cancel-report", "alice", count=2, timeout=1)
                cancelled_follower.cancel()
                try:
                    await cancelled_follower
                except asyncio.CancelledError:
                    pass
                else:
                    raise AssertionError("cancelled follower did not propagate cancellation")
                gate.release()
                leader_response, survivor_response = await asyncio.gather(leader, surviving_follower)

        assert leader_response.status_code == 200
        assert survivor_response.status_code == 200
        assert survivor_response.json()["principal"] == "alice"

    asyncio.run(scenario())


def test_cancelled_leader_unblocks_followers_with_gateway_error():
    async def scenario():
        lab = OriginLab()
        lab.grant("alice", "leader-cancel-report")
        origin_transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(
            transport=origin_transport, base_url="http://origin.test"
        ) as origin:
            gate = AsyncBarrier("hold-cancelled-leader")
            lab.attach_barrier("leader-cancel-report", gate)
            coalescer = SyntheticCoalescer(origin_client=origin)
            proxy_transport = httpx.ASGITransport(app=coalescer.create_app())
            async with httpx.AsyncClient(
                transport=proxy_transport, base_url="http://proxy.test"
            ) as proxy:
                leader = asyncio.create_task(
                    proxy.get(
                        "/resource/leader-cancel-report",
                        headers={"X-REMNANT-PRINCIPAL": "alice"},
                    )
                )
                await gate.wait_until_reached(timeout=1)
                follower = asyncio.create_task(
                    proxy.get(
                        "/resource/leader-cancel-report",
                        headers={"X-REMNANT-PRINCIPAL": "bob"},
                    )
                )
                await coalescer.wait_for_followers(
                    "leader-cancel-report", "alice", count=1, timeout=1
                )
                leader.cancel()
                try:
                    await leader
                except asyncio.CancelledError:
                    pass
                else:
                    raise AssertionError("cancelled leader did not propagate cancellation")
                follower_response = await follower

        assert follower_response.status_code == 502
        assert follower_response.json()["error"] == "leader_cancelled"

    asyncio.run(scenario())
