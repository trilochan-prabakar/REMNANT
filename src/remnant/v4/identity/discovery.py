"""Differential probing of response-affecting request dimensions."""
from __future__ import annotations
import hashlib
import re
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Awaitable, Callable, Mapping
from urllib.parse import urlencode, urlsplit, urlunsplit

_SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_ALLOWED_METHODS = {"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"}

class IdentityDimensionLocation(StrEnum):
    HEADER = "header"
    QUERY = "query"
    HOST = "host"
    METHOD = "method"

@dataclass(frozen=True, slots=True)
class IdentityDimension:
    name: str
    location: IdentityDimensionLocation
    baseline_value: str
    variant_value: str
    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not _SAFE_NAME.fullmatch(self.name):
            raise ValueError("dimension name must be a safe label")
        if not isinstance(self.location, IdentityDimensionLocation):
            raise TypeError("location must be an IdentityDimensionLocation")
        for label, value in (("baseline_value", self.baseline_value), ("variant_value", self.variant_value)):
            if not isinstance(value, str) or not value or len(value) > 512:
                raise ValueError(f"{label} must be a 1-512 character string")
            if any(ord(char) < 32 or ord(char) == 127 for char in value):
                raise ValueError(f"{label} must not contain control characters")
        if self.baseline_value == self.variant_value:
            raise ValueError("baseline_value and variant_value must differ")
        if self.location is IdentityDimensionLocation.METHOD:
            if self.baseline_value.upper() not in _ALLOWED_METHODS or self.variant_value.upper() not in _ALLOWED_METHODS:
                raise ValueError("method probes must use supported HTTP methods")
        if self.location is IdentityDimensionLocation.HEADER and not re.fullmatch(r"[A-Za-z0-9!#$%&'*+.^_|~-]+", self.name):
            raise ValueError("header dimension name is not a valid token")

@dataclass(frozen=True, slots=True)
class ProbeRequest:
    method: str
    path: str
    headers: tuple[tuple[str, str], ...] = ()
    body: bytes | None = None
    def __post_init__(self) -> None:
        if not isinstance(self.method, str) or self.method.upper() not in _ALLOWED_METHODS:
            raise ValueError("unsupported HTTP method")
        if not isinstance(self.path, str) or not self.path.startswith("/") or "://" in self.path:
            raise ValueError("path must be origin-form")
        if any(not isinstance(k, str) or not isinstance(v, str) for k, v in self.headers):
            raise TypeError("headers must contain string pairs")
        if self.body is not None and not isinstance(self.body, bytes):
            raise TypeError("body must be bytes or None")

@dataclass(frozen=True, slots=True)
class ProbeResponse:
    status_code: int
    headers: Mapping[str, str]
    body: bytes
    def __post_init__(self) -> None:
        if type(self.status_code) is not int or not 100 <= self.status_code <= 599:
            raise ValueError("status_code must be an HTTP status code")
        if not isinstance(self.headers, Mapping):
            raise TypeError("headers must be a mapping")
        if any(not isinstance(k, str) or not isinstance(v, str) for k, v in self.headers.items()):
            raise TypeError("response headers must be strings")
        if not isinstance(self.body, bytes):
            raise TypeError("body must be bytes")

@dataclass(frozen=True, slots=True)
class ResponseFingerprint:
    status_code: int
    selected_headers_sha256: str
    body_sha256: str

@dataclass(frozen=True, slots=True)
class DiscoveryResult:
    dimension: str
    location: IdentityDimensionLocation
    response_changed: bool
    baseline: ResponseFingerprint
    variant: ResponseFingerprint

ProbeSender = Callable[[ProbeRequest], Awaitable[ProbeResponse]]

class IdentityDiscoveryEngine:
    """Run one-factor-at-a-time probes without retaining raw response data."""
    DEFAULT_SELECTED_HEADERS = (
        "cache-control", "content-type", "etag", "location", "set-cookie", "vary",
        "x-remnant-identity",
    )
    def __init__(self, *, selected_headers: tuple[str, ...] | None = None) -> None:
        headers = selected_headers or self.DEFAULT_SELECTED_HEADERS
        if any(not isinstance(item, str) or not item or item != item.lower() for item in headers):
            raise ValueError("selected_headers must contain lowercase non-empty names")
        self.selected_headers = tuple(dict.fromkeys(headers))

    @staticmethod
    def _apply(request: ProbeRequest, dimension: IdentityDimension, value: str) -> ProbeRequest:
        if dimension.location is IdentityDimensionLocation.HEADER:
            headers = [(k, v) for k, v in request.headers if k.lower() != dimension.name.lower()]
            headers.append((dimension.name, value))
            return replace(request, headers=tuple(headers))
        if dimension.location is IdentityDimensionLocation.QUERY:
            parsed = urlsplit(request.path)
            query = {}
            for pair in parsed.query.split("&") if parsed.query else ():
                if not pair:
                    continue
                key, _, old_value = pair.partition("=")
                if key != dimension.name:
                    query[key] = old_value
            query[dimension.name] = value
            path = urlunsplit(("", "", parsed.path, urlencode(query), ""))
            return replace(request, path=path)
        if dimension.location is IdentityDimensionLocation.HOST:
            headers = [(k, v) for k, v in request.headers if k.lower() != "host"]
            headers.append(("Host", value))
            return replace(request, headers=tuple(headers))
        if dimension.location is IdentityDimensionLocation.METHOD:
            return replace(request, method=value.upper())
        raise ValueError(f"unsupported identity dimension location: {dimension.location}")

    def _fingerprint(self, response: ProbeResponse) -> ResponseFingerprint:
        normalized = {key.lower(): value for key, value in response.headers.items()}
        selected = {name: normalized.get(name, "") for name in self.selected_headers}
        header_digest = hashlib.sha256(repr(sorted(selected.items())).encode("utf-8")).hexdigest()
        body_digest = hashlib.sha256(response.body).hexdigest()
        return ResponseFingerprint(response.status_code, header_digest, body_digest)

    async def discover(self, baseline_request: ProbeRequest, dimensions: tuple[IdentityDimension, ...] | list[IdentityDimension], sender: ProbeSender) -> tuple[DiscoveryResult, ...]:
        if not isinstance(baseline_request, ProbeRequest):
            raise TypeError("baseline_request must be a ProbeRequest")
        if not callable(sender):
            raise TypeError("sender must be an async callable")
        if not isinstance(dimensions, (tuple, list)) or not dimensions:
            raise ValueError("at least one identity dimension is required")
        if any(not isinstance(item, IdentityDimension) for item in dimensions):
            raise TypeError("dimensions must contain IdentityDimension values")
        names = [item.name for item in dimensions]
        if len(names) != len(set(names)):
            raise ValueError("dimension names must be unique within a discovery run")
        results = []
        for dimension in dimensions:
            dimension_baseline_request = self._apply(
                baseline_request, dimension, dimension.baseline_value
            )
            baseline_response = await sender(dimension_baseline_request)
            if not isinstance(baseline_response, ProbeResponse):
                raise TypeError("sender must return ProbeResponse")
            baseline = self._fingerprint(baseline_response)

            variant_request = self._apply(
                baseline_request, dimension, dimension.variant_value
            )
            variant_response = await sender(variant_request)
            if not isinstance(variant_response, ProbeResponse):
                raise TypeError("sender must return ProbeResponse")
            variant = self._fingerprint(variant_response)
            results.append(
                DiscoveryResult(
                    dimension.name, dimension.location, variant != baseline, baseline, variant
                )
            )
        return tuple(results)
