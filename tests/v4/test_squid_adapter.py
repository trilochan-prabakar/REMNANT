"""Tests for the pinned Squid 7.8 adapter capability boundary."""
import asyncio

import httpx
import pytest

from remnant.v4.adapters.base import AdapterPhase, ProxyRequest
from remnant.v4.adapters.squid import Squid78BlackBoxAdapter


def test_squid_adapter_declares_only_client_visible_completion():
    adapter = Squid78BlackBoxAdapter(endpoint="http://127.0.0.1:18083")
    capabilities = adapter.capabilities
    assert capabilities.adapter_name == "squid"
    assert capabilities.version == "7.8"
    assert capabilities.supported_phases == (AdapterPhase.RESPONSE_COMPLETE,)
    assert capabilities.response_mode == "unknown"
    assert "internal follower admission" in " ".join(capabilities.notes)


@pytest.mark.parametrize(
    "endpoint",
    [
        "https://127.0.0.1:18083",
        "http://example.com:18083",
        "http://127.0.0.1",
        "http://user:pass@127.0.0.1:18083",
        "http://127.0.0.1:18083/path",
        "http://127.0.0.1:18083/?x=1",
    ],
)
def test_squid_adapter_rejects_non_loopback_or_ambiguous_endpoints(endpoint):
    with pytest.raises(ValueError, match="loopback"):
        Squid78BlackBoxAdapter(endpoint=endpoint)


def test_squid_adapter_delegates_http_and_reports_only_completion():
    async def scenario():
        adapter = Squid78BlackBoxAdapter(
            endpoint="http://127.0.0.1:18083",
        )
        async def handler(request):
            if request.url.path == "/health":
                return httpx.Response(200)
            return httpx.Response(200, content=b"controlled")
        adapter._client._transport = httpx.MockTransport(handler)
        await adapter.start()
        response = await adapter.send_request(
            ProxyRequest("squid-req-1", "GET", "/resource")
        )
        assert response.body == b"controlled"
        observations = await adapter.collect_observations()
        assert len(observations) == 1
        assert observations[0].phase is AdapterPhase.RESPONSE_COMPLETE
        assert observations[0].source == "client_observation"
        await adapter.stop()
    asyncio.run(scenario())
