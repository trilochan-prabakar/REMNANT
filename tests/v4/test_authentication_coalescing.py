"""Cross-component test for authentication revocation during an in-flight coalesced request."""
import asyncio

import httpx

from remnant.v4.adapters.synthetic import SyntheticCoalescer
from remnant.v4.authentication.state import (
    AuthStateController, AuthenticationResultState, CredentialState,
)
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
            coalescer = SyntheticCoalescer(
                origin_client=origin, journal=journal, auth_controller=auth
            )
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

        bob_admission = next(
            e for e in events
            if e.event_type.value == "authentication.admission_decided"
            and e.principal_label == "bob"
        )
        bob_follower_join = next(
            e for e in events
            if e.event_type.value == "coalescing.follower_joined"
            and e.principal_label == "bob"
        )
        assert dict(bob_admission.metadata)["decision"] == "allow"
        assert bob_admission.request_id == bob_follower_join.request_id
        assert bob_admission.sequence < bob_follower_join.sequence
        assert bob_follower_join.sequence < bob_revoked
        bob_origin_auth_evaluations = [
            e for e in events
            if e.event_type.value == "authentication.evaluated"
            and e.principal_label == "bob"
        ]
        assert bob_origin_auth_evaluations == []

    asyncio.run(scenario())



def test_revoked_principal_is_denied_before_follower_admission():
    async def scenario():
        journal = EventJournal()
        auth = AuthStateController(journal)
        auth.register("alice")
        auth.register("bob", credential_state=CredentialState.REVOKED)
        lab = OriginLab(journal=journal, auth_controller=auth)
        lab.grant("alice", "pre-revoked-report")
        lab.grant("bob", "pre-revoked-report")
        gate = AsyncBarrier("hold-valid-leader")
        lab.attach_barrier("pre-revoked-report", gate)
        origin_transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(transport=origin_transport, base_url="http://origin.test") as origin:
            coalescer = SyntheticCoalescer(
                origin_client=origin, journal=journal, auth_controller=auth
            )
            proxy_transport = httpx.ASGITransport(app=coalescer.create_app())
            async with httpx.AsyncClient(transport=proxy_transport, base_url="http://proxy.test") as proxy:
                alice_task = asyncio.create_task(proxy.get(
                    "/resource/pre-revoked-report",
                    headers={"X-REMNANT-PRINCIPAL": "alice"},
                ))
                await gate.wait_until_reached(timeout=1)
                bob_response = await proxy.get(
                    "/resource/pre-revoked-report",
                    headers={"X-REMNANT-PRINCIPAL": "bob"},
                )
                assert bob_response.status_code == 403
                gate.release()
                alice_response = await alice_task

        assert alice_response.status_code == 200
        events = journal.snapshot()
        bob_admission = next(
            event for event in events
            if event.event_type.value == "authentication.admission_decided"
            and event.principal_label == "bob"
        )
        assert dict(bob_admission.metadata)["decision"] == "deny"
        assert not any(
            event.event_type.value == "coalescing.follower_joined"
            and event.principal_label == "bob"
            for event in events
        )
        decision = evaluate_recipient(
            principal_label="bob",
            expected_authorized=False,
            response_status=bob_response.status_code,
            response_body=bob_response.content,
            known_canaries={
                "alice": lab.canary_for("alice", "pre-revoked-report"),
                "bob": lab.canary_for("bob", "pre-revoked-report"),
            },
        )
        assert decision.classification is OracleClassification.SAFE
        assert len(lab.observations()) == 1

    asyncio.run(scenario())


def test_pending_principal_is_not_admitted_to_an_existing_flight():
    async def scenario():
        journal = EventJournal()
        auth = AuthStateController(journal)
        auth.register("alice")
        auth.register("bob", result_state=AuthenticationResultState.DELAYED)
        lab = OriginLab(journal=journal, auth_controller=auth)
        lab.grant("alice", "pending-report")
        gate = AsyncBarrier("hold-pending-leader")
        lab.attach_barrier("pending-report", gate)
        origin_transport = httpx.ASGITransport(app=lab.create_app())
        async with httpx.AsyncClient(transport=origin_transport, base_url="http://origin.test") as origin:
            coalescer = SyntheticCoalescer(
                origin_client=origin, journal=journal, auth_controller=auth
            )
            proxy_transport = httpx.ASGITransport(app=coalescer.create_app())
            async with httpx.AsyncClient(transport=proxy_transport, base_url="http://proxy.test") as proxy:
                alice_task = asyncio.create_task(proxy.get(
                    "/resource/pending-report",
                    headers={"X-REMNANT-PRINCIPAL": "alice"},
                ))
                await gate.wait_until_reached(timeout=1)
                bob_response = await proxy.get(
                    "/resource/pending-report",
                    headers={"X-REMNANT-PRINCIPAL": "bob"},
                )
                assert bob_response.status_code == 503
                gate.release()
                alice_response = await alice_task

        assert alice_response.status_code == 200
        events = journal.snapshot()
        bob_admission = next(
            event for event in events
            if event.event_type.value == "authentication.admission_decided"
            and event.principal_label == "bob"
        )
        assert dict(bob_admission.metadata)["decision"] == "pending"
        assert not any(
            event.event_type.value == "coalescing.follower_joined"
            and event.principal_label == "bob"
            for event in events
        )
        decision = evaluate_recipient(
            principal_label="bob",
            expected_authorized=None,
            response_status=bob_response.status_code,
            response_body=bob_response.content,
            known_canaries={
                "alice": lab.canary_for("alice", "pending-report"),
                "bob": lab.canary_for("bob", "pending-report"),
            },
        )
        assert decision.classification is OracleClassification.INCONCLUSIVE
        assert len(lab.observations()) == 1

    asyncio.run(scenario())
