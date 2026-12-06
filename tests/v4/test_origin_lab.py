"""Tests for the synthetic principal-aware origin fixture."""
import asyncio

import httpx

from remnant.v4.origin.lab import OriginLab


def test_origin_returns_principal_specific_canaries_and_denies_other_principal():
    async def scenario():
        lab = OriginLab()
        lab.grant("alice", "report-1")
        app = lab.create_app()
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://origin.test") as client:
            alice = await client.get(
                "/resource/report-1", headers={"X-REMNANT-PRINCIPAL": "alice"}
            )
            bob = await client.get(
                "/resource/report-1", headers={"X-REMNANT-PRINCIPAL": "bob"}
            )

        assert alice.status_code == 200
        assert bob.status_code == 403
        assert alice.json()["canary"] == lab.canary_for("alice", "report-1")
        assert alice.json()["canary"] != lab.canary_for("bob", "report-1")
        assert [item.status_code for item in lab.observations()] == [200, 403]

    asyncio.run(scenario())


def test_revocation_takes_effect_for_subsequent_requests():
    async def scenario():
        lab = OriginLab()
        lab.grant("alice", "report-2")
        lab.revoke("alice", "report-2")
        transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(transport=transport, base_url="http://origin.test") as client:
            response = await client.get(
                "/resource/report-2", headers={"X-REMNANT-PRINCIPAL": "alice"}
            )
        assert response.status_code == 403

    asyncio.run(scenario())


def test_origin_records_correlated_events():
    async def scenario():
        lab = OriginLab()
        lab.grant("alice", "report-3")
        transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(transport=transport, base_url="http://origin.test") as client:
            await client.get(
                "/resource/report-3", headers={"X-REMNANT-PRINCIPAL": "alice"}
            )
        events = lab.journal.snapshot()
        assert [event.sequence for event in events] == [1, 2, 3]
        assert len({event.request_id for event in events}) == 1
        assert events[-1].event_type.value == "origin.response_ready"

    asyncio.run(scenario())



def test_origin_barrier_holds_request_until_controller_release():
    async def scenario():
        from remnant.v4.scheduler.barriers import AsyncBarrier

        lab = OriginLab()
        lab.grant("alice", "gated-report")
        barrier = AsyncBarrier("before-origin-authorization")
        lab.attach_barrier("gated-report", barrier)
        transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(transport=transport, base_url="http://origin.test") as client:
            request = asyncio.create_task(
                client.get(
                    "/resource/gated-report",
                    headers={"X-REMNANT-PRINCIPAL": "alice"},
                )
            )
            await barrier.wait_until_reached(timeout=1)
            assert not request.done()
            assert [e.event_type.value for e in lab.journal.snapshot()] == [
                "request.received",
                "scheduler.barrier_reached",
            ]
            barrier.release()
            response = await request

        assert response.status_code == 200
        types = [event.event_type.value for event in lab.journal.snapshot()]
        assert types.index("scheduler.barrier_released") < types.index("authorization.decided")

    asyncio.run(scenario())


def test_origin_streaming_emits_ordered_body_chunk_events():
    async def scenario():
        lab = OriginLab()
        lab.grant("alice", "stream-report")
        lab.set_resource_content("stream-report", "A sufficiently long synthetic response for chunk testing.")
        lab.configure_streaming("stream-report", chunk_size=12)
        transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(transport=transport, base_url="http://origin.test") as client:
            response = await client.get(
                "/resource/stream-report",
                headers={"X-REMNANT-PRINCIPAL": "alice"},
            )

        assert response.status_code == 200
        assert response.json()["principal"] == "alice"
        events = lab.journal.snapshot()
        chunk_events = [e for e in events if e.event_type.value == "origin.body_chunk_emitted"]
        assert len(chunk_events) > 1
        assert [dict(e.metadata)["chunk_index"] for e in chunk_events] == list(
            range(1, len(chunk_events) + 1)
        )

    asyncio.run(scenario())


def test_real_proxy_matrix_correlates_controlled_origin_observation_ids():
    from scripts.v4.run_proxy_matrix import index_origin_observations

    observations = [
        {"principal": "alice", "origin_request_id": "origin-1"},
        {"principal": "bob", "origin_request_id": "origin-2"},
        {"principal": "alice", "origin_request_id": "origin-3"},
        {"principal": "carol", "origin_request_id": "origin-2"},
        # The fixture does not emit this alternate key; ignore malformed records.
        {"principal": "dave", "request_id": "wrong-field-name"},
        {"principal": None, "origin_request_id": "origin-4"},
    ]

    ids_by_principal, owners_by_id = index_origin_observations(observations)

    assert ids_by_principal == {
        "alice": {"origin-1", "origin-3"},
        "bob": {"origin-2"},
        "carol": {"origin-2"},
    }
    assert owners_by_id == {
        "origin-1": {"alice"},
        "origin-2": {"bob", "carol"},
        "origin-3": {"alice"},
    }
