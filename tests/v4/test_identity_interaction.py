"""Tests for pairwise 2x2 identity-dimension interaction discovery."""
import asyncio

import pytest

from remnant.v4.identity.discovery import (
    IdentityDimension, IdentityDimensionLocation, ProbeRequest, ProbeResponse,
)
from remnant.v4.identity.interaction import PairwiseInteractionDiscovery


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
        assert "tenant" not in repr(result)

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
