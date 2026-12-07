"""Version-pinned black-box contract for the Trickster 2.2.0 lab target.

Only client-visible response completion is claimed. Origin observations are
collected by the integration harness; they do not establish internal
coalescing admission or other proxy-internal lifecycle phases.
"""
from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from urllib.parse import urlsplit

import httpx

from remnant.v4.adapters.base import (
    AdapterCapabilities, AdapterPhase, ProxyObservation, ProxyRequest, ProxyResponse,
)
from remnant.v4.adapters.httpx_client import HTTPXBlackBoxAdapter

ResetCallback = Callable[[], Awaitable[None]]


class Trickster220BlackBoxAdapter:
    """Typed Trickster 2.2.0 adapter for an already-running loopback lab instance."""

    VERSION = "2.2.0"

    def __init__(
        self,
        *,
        endpoint: str,
        reset_callback: ResetCallback | None = None,
        timeout_seconds: float = 15.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        parsed = urlsplit(endpoint)
        if (
            parsed.scheme != "http"
            or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
            or parsed.port is None
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
            or parsed.username
            or parsed.password
        ):
            raise ValueError(
                "Trickster 2.2.0 endpoint must be an HTTP loopback host:port URL"
            )
        self._client = HTTPXBlackBoxAdapter(
            origin_base_url=endpoint.rstrip("/"),
            proxy_url=None,
            direct_endpoint=True,
            capabilities=AdapterCapabilities(
                adapter_name="trickster",
                version=self.VERSION,
                supported_phases=(AdapterPhase.RESPONSE_COMPLETE,),
                response_mode="unknown",
                notes=(
                    "Pinned target contract: Trickster 2.2.0.",
                    "Only client-visible response completion is observed.",
                    "Origin logs correlate upstream fetches but do not prove internal coalescing admission.",
                    "No proxy-internal lifecycle phase or response-sharing decision is inferred.",
                ),
            ),
            timeout_seconds=timeout_seconds,
            reset_callback=reset_callback,
            transport=transport,
        )

    @property
    def capabilities(self) -> AdapterCapabilities:
        return self._client.capabilities

    async def start(self) -> None:
        await self._client.start()

    async def stop(self) -> None:
        await self._client.stop()

    async def reset(self) -> None:
        await self._client.reset()

    async def configure(self, configuration: Mapping[str, object]) -> None:
        await self._client.configure(configuration)

    async def send_request(self, request: ProxyRequest) -> ProxyResponse:
        return await self._client.send_request(request)

    async def collect_observations(self) -> tuple[ProxyObservation, ...]:
        return await self._client.collect_observations()

    async def health_check(self) -> bool:
        return await self._client.health_check()
