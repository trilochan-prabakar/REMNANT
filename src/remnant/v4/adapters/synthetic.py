"""Synthetic request-coalescing target for controlled isolation experiments."""
from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass, field
from enum import StrEnum
from collections.abc import Mapping
from typing import Any
from uuid import uuid4

import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.responses import Response

from remnant.v4.authentication.state import AuthDecisionStatus, AuthStateController
from remnant.v4.core.events import EventJournal, EventType


class CoalescingKeyMode(StrEnum):
    RESOURCE_ONLY = "resource_only"
    PRINCIPAL_RESOURCE = "principal_resource"


@dataclass(frozen=True, slots=True)
class ResponseSnapshot:
    status_code: int
    headers: tuple[tuple[str, str], ...]
    body: bytes


@dataclass
class _Flight:
    flight_id: str
    resource_id: str
    key: tuple[str, ...]
    leader_principal: str
    leader_request_id: str
    future: asyncio.Future[ResponseSnapshot]
    condition: asyncio.Condition = field(default_factory=asyncio.Condition)
    follower_count: int = 0


_RESOURCE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_SAFE_RESPONSE_HEADERS = {
    "content-type",
    "cache-control",
    "vary",
    "set-cookie",
    "etag",
}


class SyntheticCoalescer:
    """Controlled singleflight implementation with explicit keying policies.

    RESOURCE_ONLY intentionally models an unsafe shared-flight key for
    principal-specific origin responses. PRINCIPAL_RESOURCE partitions flights
    by both resource and synthetic principal. This is a fault-injection fixture,
    not a production proxy or a model of every proxy implementation.
    """

    def __init__(
        self,
        *,
        origin_client: httpx.AsyncClient,
        key_mode: CoalescingKeyMode = CoalescingKeyMode.RESOURCE_ONLY,
        journal: EventJournal | None = None,
        vary_headers: tuple[str, ...] = (),
        auth_controller: AuthStateController | None = None,
    ) -> None:
        if not isinstance(origin_client, httpx.AsyncClient):
            raise TypeError("origin_client must be an httpx.AsyncClient")
        if not isinstance(key_mode, CoalescingKeyMode):
            raise TypeError("key_mode must be a CoalescingKeyMode")
        if not isinstance(vary_headers, tuple) or any(
            not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9-]{1,64}", name)
            for name in vary_headers
        ):
            raise ValueError("vary_headers must be a tuple of safe HTTP header names")
        if len({name.lower() for name in vary_headers}) != len(vary_headers):
            raise ValueError("vary_headers must not contain duplicates")
        self.origin_client = origin_client
        self.key_mode = key_mode
        self.vary_headers = tuple(name.lower() for name in vary_headers)
        if auth_controller is not None and not isinstance(auth_controller, AuthStateController):
            raise TypeError("auth_controller must be an AuthStateController or None")
        self.journal = (
            journal
            if journal is not None
            else auth_controller.journal if auth_controller is not None
            else EventJournal()
        )
        if auth_controller is not None and auth_controller.journal is not self.journal:
            raise ValueError("coalescer and authentication controller must share one EventJournal")
        self._implicit_authentication = auth_controller is None
        self.auth_controller = auth_controller if auth_controller is not None else AuthStateController(self.journal)
        self._lock = asyncio.Lock()
        self._flights: dict[tuple[str, ...], _Flight] = {}
        self._flights_by_id: dict[str, _Flight] = {}

    @staticmethod
    def _validate_principal(principal: str) -> str:
        if not isinstance(principal, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", principal):
            raise ValueError("principal must be a safe 1-128 character synthetic label")
        return principal

    @staticmethod
    def _validate_resource(resource_id: str) -> str:
        if not isinstance(resource_id, str) or not _RESOURCE_ID.fullmatch(resource_id):
            raise ValueError("resource_id must be a simple 1-128 character path-safe identifier")
        if resource_id in {".", ".."}:
            raise ValueError("resource_id cannot be a dot segment")
        return resource_id

    def _key(
        self, resource_id: str, principal: str, request_headers: Mapping[str, str] | None = None
    ) -> tuple[str, ...]:
        base = (resource_id,) if self.key_mode is CoalescingKeyMode.RESOURCE_ONLY else (resource_id, principal)
        headers = {name.lower(): value for name, value in (request_headers or {}).items()}
        vary = tuple(f"{name}={headers.get(name, '')}" for name in self.vary_headers)
        conditionals = tuple(
            f"{name}={headers.get(name, '')}"
            for name in ("if-none-match", "if-modified-since")
        )
        return base + vary + conditionals

    async def handle_request(
        self, resource_id: str, principal: str, request_headers: Mapping[str, str] | None = None
    ) -> Response:
        resource_id = self._validate_resource(resource_id)
        principal = self._validate_principal(principal)
        if request_headers is not None and (
            not isinstance(request_headers, Mapping)
            or any(not isinstance(k, str) or not isinstance(v, str) for k, v in request_headers.items())
        ):
            raise TypeError("request_headers must be a string-to-string mapping")
        request_id = uuid4().hex
        if self._implicit_authentication:
            # Standalone legacy fixtures have no credential registry. Register
            # synthetic principals as valid while still recording admission.
            try:
                self.auth_controller.snapshot(principal)
            except KeyError:
                self.auth_controller.register(principal)
        admission = self.auth_controller.admit(principal, request_id=request_id)
        if admission.status is not AuthDecisionStatus.ALLOW:
            pending = admission.status is AuthDecisionStatus.PENDING
            return JSONResponse(
                status_code=503 if pending else 403,
                content={"error": "authentication_pending" if pending else "forbidden"},
            )

        key = self._key(resource_id, principal, request_headers)

        async with self._lock:
            flight = self._flights.get(key)
            is_leader = flight is None
            if is_leader:
                loop = asyncio.get_running_loop()
                flight = _Flight(
                    flight_id=uuid4().hex,
                    resource_id=resource_id,
                    key=key,
                    leader_principal=principal,
                    leader_request_id=request_id,
                    future=loop.create_future(),
                )
                self._flights[key] = flight
                self._flights_by_id[flight.flight_id] = flight
                self.journal.record(
                    EventType.COALESCING_LEADER_STARTED,
                    request_id=request_id,
                    principal_label=principal,
                    metadata={
                        "resource_id": resource_id,
                        "key_mode": self.key_mode.value,
                        "flight_id": flight.flight_id,
                    },
                )
            else:
                async with flight.condition:
                    flight.follower_count += 1
                    follower_count = flight.follower_count
                    flight.condition.notify_all()
                self.journal.record(
                    EventType.COALESCING_FOLLOWER_JOINED,
                    request_id=request_id,
                    principal_label=principal,
                    metadata={
                        "resource_id": resource_id,
                        "leader_principal": flight.leader_principal,
                        "follower_count": follower_count,
                        "key_mode": self.key_mode.value,
                        "flight_id": flight.flight_id,
                    },
                )

        assert flight is not None
        if not is_leader:
            snapshot = await asyncio.shield(flight.future)
            return self._to_response(snapshot)

        try:
            try:
                upstream = await self.origin_client.get(
                    f"/resource/{resource_id}",
                    headers={
                        "X-REMNANT-PRINCIPAL": principal,
                        **{
                            name: value for name, value in (request_headers or {}).items()
                            if name.lower() in self.vary_headers or name.lower() in {"if-none-match", "if-modified-since"}
                        },
                    },
                )
                snapshot = ResponseSnapshot(
                    status_code=upstream.status_code,
                    headers=tuple(
                        (name, value)
                        for name, value in upstream.headers.items()
                        if name.lower() in _SAFE_RESPONSE_HEADERS
                    ),
                    body=upstream.content,
                )
            except Exception:
                snapshot = ResponseSnapshot(
                    status_code=502,
                    headers=(("content-type", "application/json"),),
                    body=b'{"error":"origin_unavailable"}',
                )
            if not flight.future.done():
                flight.future.set_result(snapshot)
            self.journal.record(
                EventType.COALESCING_FLIGHT_COMPLETED,
                request_id=flight.leader_request_id,
                principal_label=flight.leader_principal,
                metadata={
                    "resource_id": resource_id,
                    "flight_id": flight.flight_id,
                    "follower_count": flight.follower_count,
                    "origin_status": snapshot.status_code,
                },
            )
            return self._to_response(snapshot)
        except asyncio.CancelledError:
            if not flight.future.done():
                flight.future.set_result(
                    ResponseSnapshot(
                        status_code=502,
                        headers=(("content-type", "application/json"),),
                        body=b'{"error":"leader_cancelled"}',
                    )
                )
            raise
        finally:
            async with self._lock:
                if self._flights.get(key) is flight:
                    self._flights.pop(key, None)
                self._flights_by_id.pop(flight.flight_id, None)

    async def wait_for_followers(
        self,
        resource_id: str,
        leader_principal: str,
        *,
        count: int = 1,
        timeout: float = 10.0,
        request_headers: Mapping[str, str] | None = None,
    ) -> str:
        resource_id = self._validate_resource(resource_id)
        leader_principal = self._validate_principal(leader_principal)
        if type(count) is not int or count < 1:
            raise ValueError("count must be a positive integer")
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
            raise ValueError("timeout must be a positive number")
        key = self._key(resource_id, leader_principal, request_headers)
        async with self._lock:
            flight = self._flights.get(key)
        if flight is None:
            raise KeyError("no active leader flight exists for the requested key")

        async def wait_for_count() -> None:
            async with flight.condition:
                await flight.condition.wait_for(lambda: flight.follower_count >= count)

        try:
            await asyncio.wait_for(wait_for_count(), timeout=float(timeout))
        except TimeoutError as exc:
            raise TimeoutError(
                f"timed out waiting for {count} follower(s) to join flight {flight.flight_id}"
            ) from exc
        return flight.flight_id

    async def active_flights(self) -> tuple[str, ...]:
        async with self._lock:
            return tuple(sorted(flight.flight_id for flight in self._flights.values()))

    def create_app(self) -> FastAPI:
        app = FastAPI(title="PRISM-Cache Synthetic Coalescer", docs_url=None, redoc_url=None)

        @app.get("/health")
        async def health() -> dict[str, str]:
            return {"status": "ok", "component": "synthetic-coalescer"}

        @app.get("/resource/{resource_id}")
        async def get_resource(
            resource_id: str,
            request: Request,
            x_remnant_principal: str | None = Header(default=None, alias="X-REMNANT-PRINCIPAL"),
        ) -> Response:
            if x_remnant_principal is None:
                raise HTTPException(status_code=400, detail="synthetic principal label required")
            try:
                return await self.handle_request(resource_id, x_remnant_principal, request.headers)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc

        return app

    @staticmethod
    def _to_response(snapshot: ResponseSnapshot) -> Response:
        return Response(
            content=snapshot.body,
            status_code=snapshot.status_code,
            headers=dict(snapshot.headers),
        )
