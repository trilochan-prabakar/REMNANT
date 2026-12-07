"""Tests for the HTTPX black-box proxy client adapter."""
import asyncio

import httpx
import pytest

from remnant.v4.adapters.base import (
    AdapterCapabilities,
    AdapterPhase,
    ProxyRequest,
)
from remnant.v4.adapters.httpx_client import (
    AdapterOperationUnsupported,
    HTTPXBlackBoxAdapter,
)


def _capabilities():
    return AdapterCapabilities(
        adapter_name="mock-proxy",
        version="test",
        supported_phases=(AdapterPhase.RESPONSE_COMPLETE,),
        response_mode="unknown",
        notes=("Only client-visible completion is observed.",),
    )


def test_httpx_adapter_sends_requests_and_records_only_client_completion():
    async def scenario():
        seen = []

        async def handler(request):
            seen.append(request)
            if request.url.path == "/health":
                return httpx.Response(200, content=b"ok")
            return httpx.Response(
                200,
                headers=[
                    ("content-type", "text/plain"),
                    ("set-cookie", "a=1"),
                    ("set-cookie", "b=2"),
                ],
                content=b"response",
            )

        adapter = HTTPXBlackBoxAdapter(
            origin_base_url="http://origin.test",
            proxy_url=None,
            capabilities=_capabilities(),
            transport=httpx.MockTransport(handler),
        )
        assert await adapter.health_check() is False
        await adapter.start()
        assert await adapter.health_check() is True
        response = await adapter.send_request(
            ProxyRequest("req-1", "GET", "/private", headers={"X-Test": "value"})
        )
        assert response.status_code == 200
        assert response.body == b"response"
        assert response.headers["set-cookie"] == "a=1\nb=2"
        observations = await adapter.collect_observations()
        assert len(observations) == 1
        assert observations[0].phase is AdapterPhase.RESPONSE_COMPLETE
        assert observations[0].source == "client_observation"
        assert observations[0].request_id == "req-1"
        assert len(seen) == 2  # health check plus experiment request
        await adapter.stop()

    asyncio.run(scenario())


def test_httpx_adapter_requires_start_before_request():
    async def scenario():
        adapter = HTTPXBlackBoxAdapter(
            origin_base_url="http://origin.test",
            proxy_url=None,
            capabilities=_capabilities(),
            transport=httpx.MockTransport(lambda request: httpx.Response(200)),
        )
        with pytest.raises(RuntimeError, match="started"):
            await adapter.send_request(ProxyRequest("r1", "GET", "/"))
    asyncio.run(scenario())


def test_reset_and_proxy_configuration_are_explicitly_external():
    async def scenario():
        adapter = HTTPXBlackBoxAdapter(
            origin_base_url="http://origin.test",
            proxy_url=None,
            capabilities=_capabilities(),
            transport=httpx.MockTransport(lambda request: httpx.Response(200)),
        )
        with pytest.raises(AdapterOperationUnsupported, match="target reset is external"):
            await adapter.reset()
        with pytest.raises(AdapterOperationUnsupported, match="managed by the isolated lab"):
            await adapter.configure({"cache_enabled": True})
        await adapter.configure({})
    asyncio.run(scenario())


def test_adapter_rejects_credentials_embedded_in_endpoint_urls():
    with pytest.raises(ValueError, match="embedded credentials"):
        HTTPXBlackBoxAdapter(
            origin_base_url="http://user:pass@origin.test",
            proxy_url=None,
            capabilities=_capabilities(),
            transport=httpx.MockTransport(lambda request: httpx.Response(200)),
        )


def test_httpx_adapter_accepts_direct_reverse_proxy_endpoint_mode():
    adapter = HTTPXBlackBoxAdapter(
        origin_base_url="http://127.0.0.1:8080",
        proxy_url=None,
        capabilities=_capabilities(),
        direct_endpoint=True,
    )
    assert adapter.direct_endpoint is True
    assert adapter.proxy_url is None


def test_httpx_adapter_requires_explicit_direct_mode_without_forward_proxy():
    with pytest.raises(ValueError, match="direct_endpoint=True"):
        HTTPXBlackBoxAdapter(
            origin_base_url="http://127.0.0.1:8080",
            proxy_url=None,
            capabilities=_capabilities(),
        )
    with pytest.raises(ValueError, match="cannot be combined"):
        HTTPXBlackBoxAdapter(
            origin_base_url="http://127.0.0.1:8080",
            proxy_url="http://127.0.0.1:3128",
            capabilities=_capabilities(),
            direct_endpoint=True,
        )

def test_httpx_adapter_returns_full_buffered_body_for_integrity_accounting():
    async def scenario():
        import hashlib

        expected_body = b'{"principal":"alice","canary":"synthetic"}'

        adapter = HTTPXBlackBoxAdapter(
            origin_base_url="http://origin.test",
            proxy_url=None,
            capabilities=_capabilities(),
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, content=expected_body)
            ),
        )
        await adapter.start()
        response = await adapter.send_request(
            ProxyRequest("req-integrity", "GET", "/resource")
        )
        assert response.body == expected_body
        assert len(response.body) == len(expected_body)
        assert hashlib.sha256(response.body).hexdigest() == hashlib.sha256(expected_body).hexdigest()
        observations = await adapter.collect_observations()
        assert len(observations) == 1
        assert observations[0].phase is AdapterPhase.RESPONSE_COMPLETE
        await adapter.stop()

    asyncio.run(scenario())


def test_httpx_adapter_does_not_emit_completion_observation_when_body_read_fails():
    async def scenario():
        async def handler(request):
            async def chunks():
                yield b'{"principal":"alice",'
                raise httpx.ReadError("synthetic truncated body")
            return httpx.Response(200, stream=httpx.AsyncByteStream())

        class FailingStream(httpx.AsyncByteStream):
            async def __aiter__(self):
                yield b'{"principal":"alice",'
                raise httpx.ReadError("synthetic truncated body")

        adapter = HTTPXBlackBoxAdapter(
            origin_base_url="http://origin.test",
            proxy_url=None,
            capabilities=_capabilities(),
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, stream=FailingStream())
            ),
        )
        await adapter.start()
        with pytest.raises(httpx.ReadError, match="truncated"):
            await adapter.send_request(
                ProxyRequest("req-truncated", "GET", "/resource")
            )
        assert await adapter.collect_observations() == ()
        await adapter.stop()

    asyncio.run(scenario())

