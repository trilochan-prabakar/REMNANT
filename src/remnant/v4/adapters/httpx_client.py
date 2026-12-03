"""HTTPX-backed black-box client for already-running HTTP proxies.

This adapter observes client-visible completion only. It deliberately does not
infer internal leader/follower or cache lifecycle phases.
"""
from __future__ import annotations

import asyncio
import time
from collections import defaultdict
from collections.abc import Awaitable, Callable, Mapping
from urllib.parse import urlsplit

import httpx

from remnant.v4.adapters.base import (
    AdapterCapabilities, AdapterPhase, ProxyObservation, ProxyRequest, ProxyResponse,
)


class AdapterOperationUnsupported(RuntimeError):
    """Raised when a target-specific lifecycle operation is not configured."""


ResetCallback = Callable[[], Awaitable[None]]


class HTTPXBlackBoxAdapter:
    """Send controlled requests through a configured proxy endpoint.

    The adapter does not launch or configure the proxy process. External lab
    orchestration owns proxy startup and configuration. A reset callback may
    restart/clear the target between experiments.
    """

    def __init__(
        self,
        *,
        origin_base_url: str,
        proxy_url: str | None,
        capabilities: AdapterCapabilities,
        timeout_seconds: float = 10.0,
        health_path: str = "/health",
        reset_callback: ResetCallback | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        direct_endpoint: bool = False,
    ) -> None:
        origin = urlsplit(origin_base_url)
        if origin.scheme not in {"http", "https"} or not origin.hostname or origin.username or origin.password:
            raise ValueError("origin_base_url must be an HTTP(S) URL without embedded credentials")
        if origin.query or origin.fragment:
            raise ValueError("origin_base_url must not contain query or fragment")
        if proxy_url is not None:
            proxy = urlsplit(proxy_url)
            if proxy.scheme not in {"http", "https"} or not proxy.hostname or proxy.username or proxy.password:
                raise ValueError("proxy_url must be an HTTP(S) URL without embedded credentials")
            if proxy.path not in {"", "/"} or proxy.query or proxy.fragment:
                raise ValueError("proxy_url must identify the proxy endpoint only")
        if type(direct_endpoint) is not bool:
            raise TypeError("direct_endpoint must be a bool")
        if direct_endpoint and proxy_url is not None:
            raise ValueError("direct_endpoint cannot be combined with proxy_url")
        if proxy_url is None and transport is None and not direct_endpoint:
            raise ValueError(
                "provide proxy_url for a forward proxy, direct_endpoint=True for a reverse proxy, "
                "or an explicit test transport"
            )
        if not isinstance(capabilities, AdapterCapabilities):
            raise TypeError("capabilities must be AdapterCapabilities")
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or not 0.1 <= timeout_seconds <= 120:
            raise ValueError("timeout_seconds must be between 0.1 and 120")
        if not isinstance(health_path, str) or not health_path.startswith("/") or "://" in health_path:
            raise ValueError("health_path must be an origin-form path")
        if reset_callback is not None and not callable(reset_callback):
            raise TypeError("reset_callback must be an async callable or None")

        self.origin_base_url = origin_base_url.rstrip("/")
        self.proxy_url = proxy_url
        self.direct_endpoint = direct_endpoint
        self._capabilities = capabilities
        self.timeout_seconds = float(timeout_seconds)
        self.health_path = health_path
        self._reset_callback = reset_callback
        self._transport = transport
        self._client: httpx.AsyncClient | None = None
        self._observations: list[ProxyObservation] = []
        self._lock = asyncio.Lock()

    @property
    def capabilities(self) -> AdapterCapabilities:
        return self._capabilities

    async def start(self) -> None:
        if self._client is not None:
            raise RuntimeError("adapter is already started")
        kwargs = {
            "timeout": httpx.Timeout(self.timeout_seconds),
            "follow_redirects": False,
            "trust_env": False,
        }
        if self.proxy_url is not None:
            kwargs["proxy"] = self.proxy_url
        if self._transport is not None:
            kwargs["transport"] = self._transport
        self._client = httpx.AsyncClient(**kwargs)

    async def stop(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def reset(self) -> None:
        if self._reset_callback is None:
            raise AdapterOperationUnsupported(
                "target reset is external; provide a reset_callback that clears or restarts the proxy"
            )
        await self._reset_callback()
        async with self._lock:
            self._observations.clear()

    async def configure(self, configuration: Mapping[str, object]) -> None:
        if not isinstance(configuration, Mapping):
            raise TypeError("configuration must be a mapping")
        if configuration:
            raise AdapterOperationUnsupported(
                "proxy configuration is managed by the isolated lab, not by the black-box HTTP client"
            )

    async def send_request(self, request: ProxyRequest) -> ProxyResponse:
        if self._client is None:
            raise RuntimeError("adapter must be started before sending requests")
        url = self.origin_base_url + request.path
        started = time.perf_counter()
        response = await self._client.request(
            request.method,
            url,
            headers=dict(request.headers),
            content=request.body,
        )
        elapsed = time.perf_counter() - started
        grouped: dict[str, list[str]] = defaultdict(list)
        for name, value in response.headers.multi_items():
            grouped[name.lower()].append(value)
        headers = {name: "\n".join(values) for name, values in grouped.items()}
        result = ProxyResponse(
            request_id=request.request_id,
            status_code=response.status_code,
            headers=headers,
            body=response.content,
            elapsed_seconds=elapsed,
        )
        async with self._lock:
            sequence = len(self._observations) + 1
            observation = ProxyObservation(
                observation_id=f"client-response-{sequence}",
                request_id=request.request_id,
                phase=AdapterPhase.RESPONSE_COMPLETE,
                source="client_observation",
                sequence=sequence,
            )
            self._observations.append(observation)
        return result

    async def collect_observations(self) -> tuple[ProxyObservation, ...]:
        async with self._lock:
            return tuple(self._observations)

    async def health_check(self) -> bool:
        if self._client is None:
            return False
        try:
            response = await self._client.get(self.origin_base_url + self.health_path)
        except httpx.HTTPError:
            return False
        return 200 <= response.status_code < 300
