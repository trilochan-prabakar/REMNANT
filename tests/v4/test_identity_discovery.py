"""Tests for differential response-affecting identity discovery."""
import asyncio

import pytest

from remnant.v4.identity.discovery import (
    IdentityDimension,
    IdentityDimensionLocation,
    IdentityDiscoveryEngine,
    ProbeRequest,
    ProbeResponse,
)


def test_header_dimension_discovers_response_difference_without_retaining_values():
    async def scenario():
        seen = []

        async def sender(request):
            seen.append(request)
            identity = next(
                (value for name, value in request.headers if name.lower() == "x-tenant"),
                "default",
            )
            body = f"representation:{identity}".encode()
            return ProbeResponse(
                200,
                {"Content-Type": "application/octet-stream", "ETag": f'"{identity}"'},
                body,
            )

        dimension = IdentityDimension(
            "x-tenant",
            IdentityDimensionLocation.HEADER,
            "tenant-a",
            "tenant-b",
        )
        result, = await IdentityDiscoveryEngine().discover(
            ProbeRequest("GET", "/private/report"),
            [dimension],
            sender,
        )
        assert result.response_changed
        assert len(seen) == 2
        assert dict(seen[0].headers)["x-tenant"] == "tenant-a"
        assert dict(seen[1].headers)["x-tenant"] == "tenant-b"
        assert "tenant-a" not in repr(result)
        assert "tenant-b" not in repr(result)

    asyncio.run(scenario())


def test_unchanged_response_is_reported_as_not_observed_response_affecting():
    async def scenario():
        async def sender(request):
            return ProbeResponse(200, {"content-type": "text/plain"}, b"same")

        dimension = IdentityDimension(
            "X-Region",
            IdentityDimensionLocation.HEADER,
            "north",
            "south",
        )
        result, = await IdentityDiscoveryEngine().discover(
            ProbeRequest("GET", "/public"),
            [dimension],
            sender,
        )
        assert not result.response_changed

    asyncio.run(scenario())


def test_query_dimension_preserves_unrelated_query_parameters():
    dimension = IdentityDimension(
        "tenant",
        IdentityDimensionLocation.QUERY,
        "alpha",
        "beta",
    )
    request = ProbeRequest("GET", "/report?format=json&tenant=old")
    baseline = IdentityDiscoveryEngine._apply(request, dimension, "alpha")
    variant = IdentityDiscoveryEngine._apply(request, dimension, "beta")
    assert baseline.path == "/report?format=json&tenant=alpha"
    assert variant.path == "/report?format=json&tenant=beta"


def test_host_and_method_dimensions_are_applied_independently():
    host = IdentityDimension("host", IdentityDimensionLocation.HOST, "a.test", "b.test")
    method = IdentityDimension("method", IdentityDimensionLocation.METHOD, "GET", "HEAD")
    request = ProbeRequest("GET", "/resource", headers=(("Host", "old.test"),))
    assert dict(IdentityDiscoveryEngine._apply(request, host, "a.test").headers)["Host"] == "a.test"
    assert IdentityDiscoveryEngine._apply(request, method, "HEAD").method == "HEAD"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"name": "bad header", "location": IdentityDimensionLocation.HEADER, "baseline_value": "a", "variant_value": "b"},
        {"name": "method", "location": IdentityDimensionLocation.METHOD, "baseline_value": "GET", "variant_value": "TRACE"},
        {"name": "tenant", "location": IdentityDimensionLocation.QUERY, "baseline_value": "same", "variant_value": "same"},
    ],
)
def test_invalid_identity_dimensions_are_rejected(kwargs):
    with pytest.raises(ValueError):
        IdentityDimension(**kwargs)


def test_discovery_rejects_duplicate_dimension_names():
    async def scenario():
        dimension = IdentityDimension(
            "tenant", IdentityDimensionLocation.QUERY, "a", "b"
        )
        with pytest.raises(ValueError, match="unique"):
            await IdentityDiscoveryEngine().discover(
                ProbeRequest("GET", "/resource"),
                [dimension, dimension],
                lambda request: None,
            )

    asyncio.run(scenario())
