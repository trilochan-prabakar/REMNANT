"""Tests for the pinned Trickster 2.2.0 adapter capability boundary."""
import asyncio

import httpx
import pytest

from remnant.v4.adapters.base import AdapterPhase, ProxyRequest
from remnant.v4.adapters.trickster import Trickster220BlackBoxAdapter


def test_trickster_adapter_declares_only_client_visible_completion():
    adapter = Trickster220BlackBoxAdapter(endpoint="http://127.0.0.1:18084")
    capabilities = adapter.capabilities
    assert capabilities.adapter_name == "trickster"
    assert capabilities.version == "2.2.0"
    assert capabilities.supported_phases == (AdapterPhase.RESPONSE_COMPLETE,)
    assert capabilities.response_mode == "unknown"
    assert "internal coalescing admission" in " ".join(capabilities.notes)


@pytest.mark.parametrize(
    "endpoint",
    [
        "https://127.0.0.1:18084",
        "http://example.com:18084",
        "http://127.0.0.1",
        "http://user:pass@127.0.0.1:18084",
        "http://127.0.0.1:18084/path",
        "http://127.0.0.1:18084/?x=1",
    ],
)
def test_trickster_adapter_rejects_non_loopback_or_ambiguous_endpoints(endpoint):
    with pytest.raises(ValueError, match="loopback"):
        Trickster220BlackBoxAdapter(endpoint=endpoint)


def test_trickster_adapter_delegates_http_and_reports_only_completion():
    async def scenario():
        adapter = Trickster220BlackBoxAdapter(
            endpoint="http://127.0.0.1:18084",
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, content=b"controlled")
                if request.url.path != "/health"
                else httpx.Response(200)
            ),
        )
        await adapter.start()
        response = await adapter.send_request(
            ProxyRequest("trickster-req-1", "GET", "/resource")
        )
        assert response.body == b"controlled"
        observations = await adapter.collect_observations()
        assert len(observations) == 1
        assert observations[0].phase is AdapterPhase.RESPONSE_COMPLETE
        assert observations[0].source == "client_observation"
        await adapter.stop()

    asyncio.run(scenario())
