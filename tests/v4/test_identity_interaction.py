"""Tests for pairwise 2x2 identity-dimension interaction discovery."""
import asyncio

import pytest

from remnant.v4.identity.discovery import (
    IdentityDimension, IdentityDimensionLocation, ProbeRequest, ProbeResponse,
)
from remnant.v4.identity.interaction import (
    PairwiseInteractionDiscovery, PairwiseInteractionResult,
)
from remnant.v4.identity.report import (
    build_pairwise_interaction_report, render_pairwise_interaction_report,
)


def _dimensions():
    return (
        IdentityDimension("x-tenant", IdentityDimensionLocation.HEADER, "a", "b"),
        IdentityDimension("region", IdentityDimensionLocation.QUERY, "north", "south"),
    )


def test_pairwise_discovery_runs_all_four_factorial_cells_and_detects_interaction():
    async def scenario():
        seen = []
        async def sender(request):
            seen.append(request)
            headers = dict((k.lower(), v) for k, v in request.headers)
            tenant = headers["x-tenant"]
            region = "north" if "region=north" in request.path else "south"
            # Tenant affects the representation only in the south region.
            body = b"shared" if region == "north" else (b"alpha" if tenant == "a" else b"beta")
            return ProbeResponse(200, {"content-type": "text/plain"}, body)

        result, = await PairwiseInteractionDiscovery().discover(
            ProbeRequest("GET", "/item"), _dimensions(), sender
        )
        assert len(seen) == 4
        assert len(result.cells) == 4
        assert result.first_effect_changes_by_second_level == (False, True)
        assert result.interaction_observed is True

    asyncio.run(scenario())


def test_pairwise_discovery_can_select_pairs_and_is_secret_free():
    async def scenario():
        seen = []
        async def sender(request):
            seen.append(request)
            return ProbeResponse(200, {}, b"constant")
        result, = await PairwiseInteractionDiscovery().discover(
            ProbeRequest("GET", "/item"), _dimensions(), sender,
            pairs=[("x-tenant", "region")],
        )
        assert len(seen) == 4
        assert not result.interaction_observed
        assert "north" not in repr(result)
        assert "south" not in repr(result)

    asyncio.run(scenario())


def test_pairwise_discovery_rejects_duplicate_and_unknown_pairs():
    async def scenario():
        dimensions = _dimensions()
        discovery = PairwiseInteractionDiscovery()
        async def sender(request):
            return ProbeResponse(200, {}, b"x")
        with pytest.raises(ValueError, match="duplicate"):
            await discovery.discover(
                ProbeRequest("GET", "/"), dimensions, sender,
                pairs=[("x-tenant", "region"), ("region", "x-tenant")],
            )
        with pytest.raises(ValueError, match="known"):
            await discovery.discover(
                ProbeRequest("GET", "/"), dimensions, sender,
                pairs=[("x-tenant", "missing")],
            )

    asyncio.run(scenario())



def test_pairwise_report_reconstructs_interaction_from_four_cells():
    async def scenario():
        async def sender(request):
            headers = {k.lower(): v for k, v in request.headers}
            tenant = headers["x-tenant"]
            region = "north" if "region=north" in request.path else "south"
            body = b"shared" if region == "north" else tenant.encode()
            return ProbeResponse(200, {"content-type": "text/plain"}, body)
        result, = await PairwiseInteractionDiscovery().discover(
            ProbeRequest("GET", "/item"), _dimensions(), sender
        )
        report = build_pairwise_interaction_report(
            [result], probe_set_id="pair-001", provenance="authorized-lab"
        )
        row = report["results"][0]
        assert len(row["cells"]) == 4
        assert row["interaction_observed"] is True
        assert row["first_dimension_effect_changes_by_second_level"] == [False, True]
        assert report["ground_truth"] is None
        assert report["cache_key_membership"] == "not_tested"
        assert report["security_classification"] == "not_assessed"

    asyncio.run(scenario())


def test_pairwise_report_is_deterministic_and_contains_no_probe_values():
    async def scenario():
        async def sender(request):
            return ProbeResponse(200, {}, b"same")
        result, = await PairwiseInteractionDiscovery().discover(
            ProbeRequest("GET", "/item"), _dimensions(), sender
        )
        first = render_pairwise_interaction_report(
            [result], probe_set_id="pair-002", provenance="lab"
        )
        second = render_pairwise_interaction_report(
            [result], probe_set_id="pair-002", provenance="lab"
        )
        assert first == second
        assert "north" not in first and "south" not in first
        assert "baseline_value" not in first
        assert '"interaction_observed": false' in first

    asyncio.run(scenario())


def test_pairwise_report_rejects_incomplete_or_duplicate_factorial_cells():
    async def scenario():
        async def sender(request):
            return ProbeResponse(200, {}, b"same")
        result, = await PairwiseInteractionDiscovery().discover(
            ProbeRequest("GET", "/item"), _dimensions(), sender
        )
        with pytest.raises(ValueError, match="four factorial"):
            build_pairwise_interaction_report(
                [PairwiseInteractionResult(
                    result.first_dimension, result.second_dimension, result.cells[:3],
                    result.first_effect_changes_by_second_level,
                    result.second_effect_changes_by_first_level,
                    result.interaction_observed,
                )],
                probe_set_id="pair-003", provenance="lab"
            )
        with pytest.raises(ValueError, match="duplicate"):
            build_pairwise_interaction_report(
                [result, result], probe_set_id="pair-004", provenance="lab"
            )

    asyncio.run(scenario())
