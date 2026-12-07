"""Tests for authentication- and schedule-aware pairwise orchestration."""
import asyncio
import json
from urllib.parse import parse_qs, urlsplit

import pytest

from remnant.v4.authentication.state import (
    AuthenticationResultState,
    CredentialState,
)
from remnant.v4.identity.discovery import (
    IdentityDimension,
    IdentityDimensionLocation,
    ProbeRequest,
    ProbeResponse,
)
from remnant.v4.identity.experiment import (
    PairwiseInteractionExperimentRunner,
    build_pairwise_experiment_report,
    render_pairwise_experiment_report,
)


def _dimensions():
    return (
        IdentityDimension(
            "x-tenant",
            IdentityDimensionLocation.HEADER,
            "tenant-A",
            "tenant-B",
        ),
        IdentityDimension(
            "region",
            IdentityDimensionLocation.QUERY,
            "north",
            "south",
        ),
    )


def _request():
    return ProbeRequest("GET", "/resource?fixed=1")


def test_phased_pairwise_runner_records_four_isolated_cells_and_interaction():
    async def scenario():
        seen = []

        async def sender(request):
            seen.append(request)
            headers = {key.lower(): value for key, value in request.headers}
            tenant = headers["x-tenant"]
            region = parse_qs(urlsplit(request.path).query)["region"][0]
            body = b"shared" if region == "north" else tenant.encode("utf-8")
            return ProbeResponse(200, {"content-type": "text/plain"}, body)

        result = await PairwiseInteractionExperimentRunner().run(
            _request(),
            _dimensions(),
            sender,
            probe_set_id="phase-pairwise-001",
            schedule_mode="phased",
        )

        assert result.valid
        assert len(seen) == 4
        assert len(result.observations) == 4
        assert len(result.interactions) == 1
        assert result.interactions[0].interaction_observed
        assert all(item.phase_released for item in result.observations)
        assert {
            item.transition_timing for item in result.observations
        } == {"after_phase_arrival_before_probe_dispatch"}
        assert {
            (item.first_level, item.second_level)
            for item in result.observations
        } == {
            ("baseline", "baseline"),
            ("baseline", "variant"),
            ("variant", "baseline"),
            ("variant", "variant"),
        }

    asyncio.run(scenario())


def test_concurrent_mode_applies_revocation_before_dispatch_and_never_calls_sender():
    async def scenario():
        calls = 0

        async def sender(request):
            nonlocal calls
            calls += 1
            return ProbeResponse(200, {}, b"should-not-run")

        result = await PairwiseInteractionExperimentRunner().run(
            _request(),
            _dimensions(),
            sender,
            probe_set_id="concurrent-revocation",
            schedule_mode="concurrent",
            credential_transition=CredentialState.REVOKED,
        )

        assert result.valid
        assert calls == 0
        assert len(result.observations) == 4
        assert all(item.authentication_decision == "deny" for item in result.observations)
        assert all(item.response_status == 403 for item in result.observations)
        assert all(not item.phase_released for item in result.observations)
        assert {
            item.transition_timing for item in result.observations
        } == {"before_probe_dispatch"}
        assert not result.interactions[0].interaction_observed

    asyncio.run(scenario())


def test_delayed_authentication_is_reported_as_pending_not_allowed():
    async def scenario():
        calls = 0

        async def sender(request):
            nonlocal calls
            calls += 1
            return ProbeResponse(200, {}, b"should-not-run")

        result = await PairwiseInteractionExperimentRunner().run(
            _request(),
            _dimensions(),
            sender,
            probe_set_id="pending-auth",
            result_transition=AuthenticationResultState.DELAYED,
        )

        assert calls == 0
        assert all(item.authentication_decision == "pending" for item in result.observations)
        assert all(item.response_status == 503 for item in result.observations)

    asyncio.run(scenario())


def test_report_is_deterministic_and_excludes_raw_probe_values():
    async def scenario():
        async def sender(request):
            return ProbeResponse(200, {"content-type": "text/plain"}, b"constant")

        runner = PairwiseInteractionExperimentRunner()
        result = await runner.run(
            _request(),
            _dimensions(),
            sender,
            probe_set_id="report-pairwise-001",
        )
        first = render_pairwise_experiment_report(
            result,
            probe_set_id="report-pairwise-001",
            provenance="authorized-synthetic-lab",
        )
        second = render_pairwise_experiment_report(
            result,
            probe_set_id="report-pairwise-001",
            provenance="authorized-synthetic-lab",
        )
        parsed = json.loads(first)

        assert first == second
        assert parsed["ground_truth"] is None
        assert parsed["cache_key_membership"] == "not_tested"
        assert parsed["security_classification"] == "not_assessed"
        assert len(parsed["cell_observations"]) == 4
        assert parsed["valid"]
        assert "tenant-A" not in first
        assert "tenant-B" not in first
        assert "north" not in first
        assert "south" not in first
        assert "interpretation_limits" in parsed

    asyncio.run(scenario())


def test_long_probe_set_id_does_not_overflow_event_journal_identifier():
    async def scenario():
        async def sender(request):
            return ProbeResponse(200, {}, b"constant")

        result = await PairwiseInteractionExperimentRunner().run(
            _request(),
            _dimensions(),
            sender,
            probe_set_id="p" * 128,
        )
        assert result.valid
        assert len(result.observations) == 4

    asyncio.run(scenario())


def test_invalid_authentication_transition_is_rejected():
    async def scenario():
        async def sender(request):
            return ProbeResponse(200, {}, b"constant")

        with pytest.raises(ValueError, match="invalid credential transition"):
            await PairwiseInteractionExperimentRunner().run(
                _request(),
                _dimensions(),
                sender,
                probe_set_id="invalid-transition",
                credential_initial=CredentialState.REVOKED,
                credential_transition=CredentialState.EXPIRED,
            )

    asyncio.run(scenario())


def test_empty_pair_selection_and_duplicate_pairs_are_rejected():
    async def scenario():
        async def sender(request):
            return ProbeResponse(200, {}, b"constant")

        runner = PairwiseInteractionExperimentRunner()
        with pytest.raises(ValueError, match="non-empty sequence"):
            await runner.run(
                _request(), _dimensions(), sender,
                probe_set_id="empty-pairs", pairs=[],
            )
        with pytest.raises(ValueError, match="duplicate"):
            await runner.run(
                _request(), _dimensions(), sender,
                probe_set_id="duplicate-pairs",
                pairs=[("x-tenant", "region"), ("region", "x-tenant")],
            )

    asyncio.run(scenario())
