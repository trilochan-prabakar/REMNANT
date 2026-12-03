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
