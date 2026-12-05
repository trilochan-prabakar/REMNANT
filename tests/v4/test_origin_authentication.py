"""Integration tests for authentication transitions at origin barriers."""
import asyncio

import httpx

from remnant.v4.authentication.state import (
    AuthStateController,
    AuthenticationResultState,
    CredentialState,
)
from remnant.v4.core.events import EventJournal
from remnant.v4.origin.lab import OriginLab
from remnant.v4.scheduler.barriers import AsyncBarrier


def test_credential_revocation_at_pre_authorization_barrier_denies_request():
    async def scenario():
        journal = EventJournal()
        auth = AuthStateController(journal)
        auth.register("alice", result_state=AuthenticationResultState.CACHED)
        lab = OriginLab(journal=journal, auth_controller=auth)
        lab.grant("alice", "revocation-window")
        gate = AsyncBarrier("before-auth-check")
        lab.attach_barrier("revocation-window", gate)

        transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(transport=transport, base_url="http://origin.test") as client:
            request = asyncio.create_task(
                client.get(
                    "/resource/revocation-window",
                    headers={"X-REMNANT-PRINCIPAL": "alice"},
                )
            )
            await gate.wait_until_reached(timeout=1)
            auth.set_credential_state("alice", CredentialState.REVOKED)
            gate.release()
            response = await request

        assert response.status_code == 403
        events = journal.snapshot()
        request_events = [
            event for event in events
            if event.event_type.value in {
                "request.received",
                "authentication.evaluated",
                "authorization.decided",
            }
        ]
        assert len({event.request_id for event in request_events}) == 1
        assert [event.event_type.value for event in request_events] == [
            "request.received",
            "authentication.evaluated",
            "authorization.decided",
        ]

    asyncio.run(scenario())


def test_delayed_authentication_helper_returns_pending_not_success():
    async def scenario():
        journal = EventJournal()
        auth = AuthStateController(journal)
        auth.register("alice", result_state=AuthenticationResultState.DELAYED)
        lab = OriginLab(journal=journal, auth_controller=auth)
        lab.grant("alice", "delayed-auth")
        transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(transport=transport, base_url="http://origin.test") as client:
            response = await client.get(
                "/resource/delayed-auth",
                headers={"X-REMNANT-PRINCIPAL": "alice"},
            )

        assert response.status_code == 503
        assert response.json()["error"] == "authentication_pending"

    asyncio.run(scenario())


def test_origin_rejects_auth_controller_with_separate_event_journal():
    auth = AuthStateController(EventJournal())
    try:
        OriginLab(auth_controller=auth)
    except ValueError as exc:
        assert "share one EventJournal" in str(exc)
    else:
        raise AssertionError("origin accepted an uncorrelated authentication journal")
