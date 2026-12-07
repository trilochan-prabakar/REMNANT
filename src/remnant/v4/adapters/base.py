"""Common black-box proxy adapter contract."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Mapping, Protocol, runtime_checkable

class AdapterPhase(StrEnum):
    BEFORE_UPSTREAM = "before_upstream"
    UPSTREAM_REQUEST_OBSERVED = "upstream_request_observed"
    RESPONSE_HEADERS = "response_headers"
    BODY_STREAMING = "body_streaming"
    RESPONSE_COMPLETE = "response_complete"
    STALE_REVALIDATION = "stale_revalidation"
    BACKGROUND_REFRESH = "background_refresh"

@dataclass(frozen=True, slots=True)
class AdapterCapabilities:
    adapter_name: str
    version: str
    supported_phases: tuple[AdapterPhase, ...]
    response_mode: str
    notes: tuple[str, ...] = ()
    def __post_init__(self) -> None:
        for name, value in (("adapter_name", self.adapter_name), ("version", self.version)):
            if not isinstance(value, str) or not value.strip() or len(value) > 128:
                raise ValueError(f"{name} must be a 1-128 character string")
        if len(set(self.supported_phases)) != len(self.supported_phases):
            raise ValueError("supported_phases must not contain duplicates")
        if any(not isinstance(item, AdapterPhase) for item in self.supported_phases):
            raise TypeError("supported_phases must contain AdapterPhase values")
        if self.response_mode not in {"buffered", "progressive", "mixed", "unknown"}:
            raise ValueError("unsupported response_mode")

@dataclass(frozen=True, slots=True)
class ProxyRequest:
    request_id: str
    method: str
    path: str
    headers: Mapping[str, str] = field(default_factory=dict)
    body: bytes | None = None
    def __post_init__(self) -> None:
        if not isinstance(self.request_id, str) or not self.request_id.strip():
            raise ValueError("request_id must be non-empty")
        if not isinstance(self.method, str) or not self.method.isalpha():
            raise ValueError("method must contain alphabetic characters only")
        if not isinstance(self.path, str) or not self.path.startswith("/") or "://" in self.path:
            raise ValueError("path must be an origin-form path")
        if not isinstance(self.headers, Mapping):
            raise TypeError("headers must be a mapping")
        if any(not isinstance(k, str) or not isinstance(v, str) for k, v in self.headers.items()):
            raise TypeError("header names and values must be strings")
        if self.body is not None and not isinstance(self.body, bytes):
            raise TypeError("body must be bytes or None")

@dataclass(frozen=True, slots=True)
class ProxyResponse:
    request_id: str
    status_code: int
    headers: Mapping[str, str]
    body: bytes
    elapsed_seconds: float
    def __post_init__(self) -> None:
        if not isinstance(self.request_id, str) or not self.request_id.strip():
            raise ValueError("request_id must be non-empty")
        if type(self.status_code) is not int or not 100 <= self.status_code <= 599:
            raise ValueError("status_code must be an HTTP status code")
        if not isinstance(self.headers, Mapping) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in self.headers.items()):
            raise TypeError("headers must be a string-to-string mapping")
        if not isinstance(self.body, bytes):
            raise TypeError("body must be bytes")
        if isinstance(self.elapsed_seconds, bool) or not isinstance(self.elapsed_seconds, (int, float)) or self.elapsed_seconds < 0:
            raise ValueError("elapsed_seconds must be a non-negative number")

@dataclass(frozen=True, slots=True)
class ProxyObservation:
    observation_id: str
    request_id: str | None
    phase: AdapterPhase
    source: str
    sequence: int | None = None
    def __post_init__(self) -> None:
        if not isinstance(self.observation_id, str) or not self.observation_id.strip():
            raise ValueError("observation_id must be non-empty")
        if not isinstance(self.phase, AdapterPhase):
            raise TypeError("phase must be an AdapterPhase")
        if not isinstance(self.source, str) or not self.source.strip():
            raise ValueError("source must be non-empty")
        if self.sequence is not None and (type(self.sequence) is not int or self.sequence < 1):
            raise ValueError("sequence must be a positive integer or None")

@runtime_checkable
class ProxyAdapter(Protocol):
    @property
    def capabilities(self) -> AdapterCapabilities: ...
    async def start(self) -> None: ...
    async def stop(self) -> None: ...
    async def reset(self) -> None: ...
    async def configure(self, configuration: Mapping[str, object]) -> None: ...
    async def send_request(self, request: ProxyRequest) -> ProxyResponse: ...
    async def collect_observations(self) -> tuple[ProxyObservation, ...]: ...
    async def health_check(self) -> bool: ...
