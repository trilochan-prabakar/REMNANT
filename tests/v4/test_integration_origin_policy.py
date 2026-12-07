"""Tests for response-policy controls exposed by the real-proxy origin fixture."""
import asyncio

import httpx

from tests.v4.integration.origin_app import app, state


def test_real_proxy_origin_emits_public_and_private_no_store_directives():
    async def scenario():
        await state.reset()
        await state.release()
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://origin.test") as client:
            private = await client.get(
                "/resource/private",
                headers={"X-REMNANT-PRINCIPAL": "alice"},
            )
            public = await client.get(
                "/resource/public",
                headers={"X-REMNANT-PRINCIPAL": "alice", "X-REMNANT-CACHEABLE": "true"},
            )
        assert private.headers["cache-control"] == "private, no-store"
        assert public.headers["cache-control"] == "public, max-age=60"

    asyncio.run(scenario())


def test_real_proxy_origin_vary_and_set_cookie_are_principal_and_request_specific():
    async def scenario():
        await state.reset()
        await state.release()
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://origin.test") as client:
            north = await client.get(
                "/resource/variant",
                headers={
                    "X-REMNANT-PRINCIPAL": "alice",
                    "X-REMNANT-VARY": "true",
                    "X-REMNANT-COOKIE": "true",
                    "X-REMNANT-VARIANT": "north",
                },
            )
            south = await client.get(
                "/resource/variant",
                headers={
                    "X-REMNANT-PRINCIPAL": "bob",
                    "X-REMNANT-VARY": "true",
                    "X-REMNANT-COOKIE": "true",
                    "X-REMNANT-VARIANT": "south",
                },
            )
        assert north.headers["vary"] == "X-REMNANT-VARIANT"
        assert north.json()["vary_value"] == "north"
        assert south.json()["vary_value"] == "south"
        assert north.headers["set-cookie"].startswith("session=alice;")
        assert south.headers["set-cookie"].startswith("session=bob;")

    asyncio.run(scenario())


def test_real_proxy_origin_supports_etag_conditional_revalidation():
    async def scenario():
        await state.reset()
        await state.release()
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://origin.test") as client:
            initial = await client.get(
                "/resource/revalidate",
                headers={"X-REMNANT-PRINCIPAL": "alice"},
            )
            conditional = await client.get(
                "/resource/revalidate",
                headers={
                    "X-REMNANT-PRINCIPAL": "alice",
                    "If-None-Match": initial.headers["etag"],
                },
            )
        assert initial.status_code == 200
        assert conditional.status_code == 304
        assert conditional.headers["etag"] == initial.headers["etag"]

    asyncio.run(scenario())
