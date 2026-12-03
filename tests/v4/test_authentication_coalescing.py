"""Cross-component test for authentication revocation during an in-flight coalesced request."""
import asyncio

import httpx

from remnant.v4.adapters.synthetic import SyntheticCoalescer
from remnant.v4.authentication.state import AuthStateController, CredentialState
from remnant.v4.core.events import EventJournal
from remnant.v4.origin.lab import OriginLab
from remnant.v4.oracle.recipient import OracleClassification, evaluate_recipient
from remnant.v4.scheduler.barriers import AsyncBarrier


def test_follower_revocation_during_leader_flight_is_detected():
    async def scenario():
        journal = EventJournal()
        auth = AuthStateController(journal)
        auth.register("alice")
        auth.register("bob")
        lab = OriginLab(journal=journal, auth_controller=auth)
        lab.grant("alice", "revoked-follower-report")
        lab.grant("bob", "revoked-follower-report")
        lab.set_principal_response_header(
            "alice", "revoked-follower-report", "Set-Cookie", "session=alice-session"
        )
        lab.set_principal_response_header(
            "bob", "revoked-follower-report", "Set-Cookie", "session=bob-session"
        )

        gate = AsyncBarrier("hold-leader-before-origin-auth")
        lab.attach_barrier("revoked-follower-report", gate)

        origin_transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(
            transport=origin_transport, base_url="http://origin.test"
        ) as origin:
            coalescer = SyntheticCoalescer(origin_client=origin, journal=journal)
            proxy_transport = httpx.ASGITransport(app=coalescer.create_app())
            async with httpx.AsyncClient(
                transport=proxy_transport, base_url="http://proxy.test"
            ) as proxy:
                alice_task = asyncio.create_task(
                    proxy.get(
                        "/resource/revoked-follower-report",
                        headers={"X-REMNANT-PRINCIPAL": "alice"},
                    )
                )
                await gate.wait_until_reached(timeout=1)
                bob_task = asyncio.create_task(
                    proxy.get(
                        "/resource/revoked-follower-report",
                        headers={"X-REMNANT-PRINCIPAL": "bob"},
                    )
                )
                await coalescer.wait_for_followers(
                    "revoked-follower-report", "alice", count=1, timeout=1
                )

                auth.set_credential_state("bob", CredentialState.REVOKED)
                gate.release()
                alice_response, bob_response = await asyncio.gather(alice_task, bob_task)

        assert alice_response.status_code == 200
        assert bob_response.status_code == 200
        assert bob_response.json()["principal"] == "alice"

        bob_decision = evaluate_recipient(
            principal_label="bob",
            expected_authorized=False,
            response_status=bob_response.status_code,
            response_body=bob_response.content,
            known_canaries={
                "alice": lab.canary_for("alice", "revoked-follower-report"),
                "bob": lab.canary_for("bob", "revoked-follower-report"),
            },
            response_headers=dict(bob_response.headers),
            known_principal_headers={
                "alice": {"set-cookie": "session=alice-session"},
                "bob": {"set-cookie": "session=bob-session"},
            },
        )
        assert bob_decision.classification is OracleClassification.UNSAFE
        assert bob_decision.foreign_header_match

        events = journal.snapshot()
        follower_joined = next(
            e.sequence for e in events if e.event_type.value == "coalescing.follower_joined"
        )
        bob_revoked = next(
            e.sequence for e in events
            if e.event_type.value == "authentication.state_changed"
            and e.principal_label == "bob"
            and dict(e.metadata).get("current_state") == "revoked"
        )
        assert follower_joined < bob_revoked

        bob_auth_evaluations = [
            e for e in events
            if e.event_type.value == "authentication.evaluated"
            and e.principal_label == "bob"
        ]
        assert bob_auth_evaluations == []

    asyncio.run(scenario())
