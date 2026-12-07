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


def test_origin_exposes_public_private_and_no_store_cache_controls():
    async def scenario():
        for resource, directive in (
            ("public-report", "public, max-age=60"),
            ("private-report", "private, max-age=0"),
            ("no-store-report", "private, no-store"),
        ):
            lab = OriginLab()
            lab.grant("alice", resource)
            lab.configure_response_policy(resource, cache_control=directive)
            transport = httpx.ASGITransport(app=lab.create_app())
            async with httpx.AsyncClient(transport=transport, base_url="http://origin.test") as client:
                response = await client.get(
                    f"/resource/{resource}",
                    headers={"X-REMNANT-PRINCIPAL": "alice"},
                )
            assert response.status_code == 200
            assert response.headers["cache-control"] == directive

    asyncio.run(scenario())


def test_origin_vary_header_tracks_configured_request_dimensions():
    async def scenario():
        lab = OriginLab()
        lab.grant("alice", "vary-report")
        lab.configure_response_policy(
            "vary-report", cache_control="public, max-age=60", vary=("X-REMNANT-VARIANT",)
        )
        transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(transport=transport, base_url="http://origin.test") as client:
            north = await client.get(
                "/resource/vary-report",
                headers={"X-REMNANT-PRINCIPAL": "alice", "X-REMNANT-VARIANT": "north"},
            )
            south = await client.get(
                "/resource/vary-report",
                headers={"X-REMNANT-PRINCIPAL": "alice", "X-REMNANT-VARIANT": "south"},
            )
        assert north.headers["vary"] == "X-REMNANT-VARIANT"
        assert north.json()["vary_values"] == {"x-remnant-variant": "north"}
        assert south.json()["vary_values"] == {"x-remnant-variant": "south"}
        assert north.json()["vary_values"] != south.json()["vary_values"]

    asyncio.run(scenario())


def test_origin_set_cookie_is_principal_specific():
    async def scenario():
        lab = OriginLab()
        lab.grant("alice", "cookie-report")
        lab.grant("bob", "cookie-report")
        lab.set_principal_response_header("alice", "cookie-report", "Set-Cookie", "session=alice; HttpOnly")
        lab.set_principal_response_header("bob", "cookie-report", "Set-Cookie", "session=bob; HttpOnly")
        transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(transport=transport, base_url="http://origin.test") as client:
            alice = await client.get("/resource/cookie-report", headers={"X-REMNANT-PRINCIPAL": "alice"})
            bob = await client.get("/resource/cookie-report", headers={"X-REMNANT-PRINCIPAL": "bob"})
        assert alice.headers["set-cookie"] == "session=alice; HttpOnly"
        assert bob.headers["set-cookie"] == "session=bob; HttpOnly"

    asyncio.run(scenario())


def test_origin_etag_supports_conditional_revalidation():
    async def scenario():
        lab = OriginLab()
        lab.grant("alice", "etag-report")
        lab.configure_response_policy(
            "etag-report", cache_control="public, max-age=0, must-revalidate", etag_enabled=True
        )
        transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(transport=transport, base_url="http://origin.test") as client:
            initial = await client.get("/resource/etag-report", headers={"X-REMNANT-PRINCIPAL": "alice"})
            etag = initial.headers["etag"]
            revalidated = await client.get(
                "/resource/etag-report",
                headers={"X-REMNANT-PRINCIPAL": "alice", "If-None-Match": etag},
            )
        assert initial.status_code == 200
        assert revalidated.status_code == 304
        assert revalidated.headers["etag"] == etag
        assert lab.observations()[-1].status_code == 304
        ready = [dict(event.metadata) for event in lab.journal.snapshot() if event.event_type.value == "origin.response_ready"]
        assert ready[-1]["revalidated"] is True
        assert ready[-1]["status_code"] == 304

    asyncio.run(scenario())


def test_origin_rejects_invalid_response_policy_configuration():
    import pytest

    lab = OriginLab()
    with pytest.raises(ValueError, match="cache_control"):
        lab.configure_response_policy("bad-policy", cache_control="max-age=60")
    with pytest.raises(ValueError, match="unique"):
        lab.configure_response_policy("bad-vary", vary=("Accept", "accept"))


def test_origin_stale_validator_returns_updated_representation_then_revalidates():
    async def scenario():
        lab = OriginLab()
        lab.grant("alice", "changing-report")
        lab.set_resource_content("changing-report", "version one")
        lab.configure_response_policy(
            "changing-report",
            cache_control="public, max-age=0, stale-while-revalidate=30, stale-if-error=60",
            etag_enabled=True,
        )
        transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(transport=transport, base_url="http://origin.test") as client:
            first = await client.get(
                "/resource/changing-report",
                headers={"X-REMNANT-PRINCIPAL": "alice"},
            )
            lab.set_resource_content("changing-report", "version two")
            refreshed = await client.get(
                "/resource/changing-report",
                headers={
                    "X-REMNANT-PRINCIPAL": "alice",
                    "If-None-Match": first.headers["etag"],
                },
            )
            confirmed = await client.get(
                "/resource/changing-report",
                headers={
                    "X-REMNANT-PRINCIPAL": "alice",
                    "If-None-Match": refreshed.headers["etag"],
                },
            )
        assert first.status_code == 200
        assert refreshed.status_code == 200
        assert refreshed.json()["content"] == "version two"
        assert refreshed.headers["etag"] != first.headers["etag"]
        assert confirmed.status_code == 304
        assert confirmed.headers["etag"] == refreshed.headers["etag"]

    asyncio.run(scenario())
