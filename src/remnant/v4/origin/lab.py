"""A controlled FastAPI origin for synthetic principal-isolation experiments."""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import re
import secrets
from dataclasses import dataclass, field
from typing import AsyncIterator
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse

from remnant.v4.authentication.state import AuthDecisionStatus, AuthStateController
from remnant.v4.core.events import EventJournal, EventType
from remnant.v4.scheduler.barriers import AsyncBarrier
from remnant.v4.scheduler.cohort import CohortBarrier


@dataclass(frozen=True, slots=True)
class OriginObservation:
    request_id: str
    principal_label: str
    resource_id: str
    allowed: bool
    status_code: int


@dataclass
class OriginLab:
    """Synthetic origin state. No production credentials or user data belong here."""

    journal: EventJournal = field(default_factory=EventJournal)
    auth_controller: AuthStateController | None = None
    _grants: dict[str, set[str]] = field(default_factory=dict, repr=False)
    _resources: dict[str, str] = field(default_factory=dict, repr=False)
    _principal_headers: dict[tuple[str, str], dict[str, str]] = field(default_factory=dict, repr=False)
    _observations: list[OriginObservation] = field(default_factory=list, repr=False)
    _barriers: dict[str, AsyncBarrier | CohortBarrier] = field(default_factory=dict, repr=False)
    _streaming: dict[str, tuple[int, float]] = field(default_factory=dict, repr=False)
    _canary_key: bytes = field(default_factory=lambda: secrets.token_bytes(32), repr=False)
    response_delay_seconds: float = 0.0

    def __post_init__(self) -> None:
        self._validate_delay(self.response_delay_seconds)
        if self.auth_controller is not None:
            if not isinstance(self.auth_controller, AuthStateController):
                raise TypeError("auth_controller must be an AuthStateController or None")
            if self.auth_controller.journal is not self.journal:
                raise ValueError("origin and authentication controller must share one EventJournal")

    @staticmethod
    def _validate_label(value: str, field_name: str) -> str:
        if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", value):
            raise ValueError(f"{field_name} must be a safe 1-128 character synthetic label")
        return value

    @staticmethod
    def _validate_delay(value: float) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 10:
            raise ValueError("delay must be between 0 and 10 seconds")

    def grant(self, principal: str, resource_id: str) -> None:
        principal = self._validate_label(principal, "principal")
        resource_id = self._validate_label(resource_id, "resource_id")
        self._grants.setdefault(principal, set()).add(resource_id)
        self._resources.setdefault(resource_id, f"synthetic-content:{resource_id}:v1")

    def revoke(self, principal: str, resource_id: str) -> None:
        principal = self._validate_label(principal, "principal")
        resource_id = self._validate_label(resource_id, "resource_id")
        self._grants.get(principal, set()).discard(resource_id)

    def set_resource_content(self, resource_id: str, content: str) -> None:
        resource_id = self._validate_label(resource_id, "resource_id")
        if not isinstance(content, str) or not content.strip() or len(content) > 4096:
            raise ValueError("content must contain 1-4096 characters")
        self._resources[resource_id] = content

    def set_principal_response_header(
        self, principal: str, resource_id: str, name: str, value: str
    ) -> None:
        """Configure a synthetic principal-specific response header for leakage tests."""
        principal = self._validate_label(principal, "principal")
        resource_id = self._validate_label(resource_id, "resource_id")
        if not isinstance(name, str) or name.lower() not in {"set-cookie", "x-remnant-identity"}:
            raise ValueError("only Set-Cookie and X-REMNANT-IDENTITY are supported")
        if (
            not isinstance(value, str)
            or not value
            or len(value) > 512
            or any(ord(char) < 32 or ord(char) == 127 for char in value)
        ):
            raise ValueError("header value must be 1-512 characters without control characters")
        self._principal_headers.setdefault((principal, resource_id), {})[name.lower()] = value

    def set_response_delay(self, seconds: float) -> None:
        self._validate_delay(seconds)
        self.response_delay_seconds = float(seconds)

    def attach_barrier(self, resource_id: str, barrier: AsyncBarrier | CohortBarrier) -> None:
        """Pause requests at a pre-authorization checkpoint or participant cohort."""
        resource_id = self._validate_label(resource_id, "resource_id")
        if not isinstance(barrier, (AsyncBarrier, CohortBarrier)):
            raise TypeError("barrier must be an AsyncBarrier or CohortBarrier")
        if resource_id in self._barriers:
            raise ValueError(f"a barrier is already attached to {resource_id!r}")
        self._barriers[resource_id] = barrier

    def configure_streaming(
        self, resource_id: str, *, chunk_size: int = 32, inter_chunk_delay_seconds: float = 0.0
    ) -> None:
        resource_id = self._validate_label(resource_id, "resource_id")
        if type(chunk_size) is not int or not 1 <= chunk_size <= 65536:
            raise ValueError("chunk_size must be an integer between 1 and 65536")
        self._validate_delay(inter_chunk_delay_seconds)
        self._streaming[resource_id] = (chunk_size, float(inter_chunk_delay_seconds))

    def is_authorized(self, principal: str, resource_id: str) -> bool:
        return resource_id in self._grants.get(principal, set())

    def canary_for(self, principal: str, resource_id: str) -> str:
        """Return a stable synthetic canary; callers must not persist its value."""
        message = f"{principal}\0{resource_id}".encode("utf-8")
        return hmac.new(self._canary_key, message, hashlib.sha256).hexdigest()

    def observations(self) -> tuple[OriginObservation, ...]:
        return tuple(self._observations)

    def create_app(self) -> FastAPI:
        app = FastAPI(title="PRISM-Cache Controlled Origin", docs_url=None, redoc_url=None)

        @app.get("/health")
        async def health() -> dict[str, str]:
            return {"status": "ok", "component": "controlled-origin"}

        @app.get("/resource/{resource_id}")
        async def get_resource(
            resource_id: str,
            x_remnant_principal: str | None = Header(default=None, alias="X-REMNANT-PRINCIPAL"),
        ):
            principal = x_remnant_principal
            if principal is None:
                raise HTTPException(status_code=400, detail="synthetic principal label required")
            try:
                principal = self._validate_label(principal, "principal")
                resource_id = self._validate_label(resource_id, "resource_id")
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc

            request_id = uuid4().hex
            self.journal.record(
                EventType.REQUEST_RECEIVED,
                request_id=request_id,
                principal_label=principal,
                metadata={"resource_id": resource_id},
            )

            barrier = self._barriers.get(resource_id)
            if isinstance(barrier, CohortBarrier):
                await barrier.arrive(principal, request_id=request_id)
            elif isinstance(barrier, AsyncBarrier):
                self.journal.record(
                    EventType.BARRIER_REACHED,
                    request_id=request_id,
                    principal_label=principal,
                    metadata={
                        "barrier": barrier.name,
                        "checkpoint": "origin.pre_authorization",
                    },
                )
                await barrier.checkpoint()
                self.journal.record(
                    EventType.BARRIER_RELEASED,
                    request_id=request_id,
                    principal_label=principal,
                    metadata={
                        "barrier": barrier.name,
                        "checkpoint": "origin.pre_authorization",
                    },
                )

            if self.response_delay_seconds:
                await asyncio.sleep(self.response_delay_seconds)

            auth_decision = (
                self.auth_controller.evaluate(principal, request_id=request_id)
                if self.auth_controller is not None
                else None
            )
            allowed = self.is_authorized(principal, resource_id) and (
                auth_decision is None or auth_decision.status is AuthDecisionStatus.ALLOW
            )
            pending = auth_decision is not None and auth_decision.status is AuthDecisionStatus.PENDING
            status = 200 if allowed else 503 if pending else 403
            self.journal.record(
                EventType.AUTHORIZATION_DECIDED,
                request_id=request_id,
                principal_label=principal,
                metadata={"resource_id": resource_id, "allowed": allowed, "status_code": status},
            )
            self._observations.append(
                OriginObservation(request_id, principal, resource_id, allowed, status)
            )
            if not allowed:
                return JSONResponse(
                    status_code=status,
                    content={
                        "error": "authentication_pending" if pending else "forbidden",
                        "request_id": request_id,
                    },
                )

            payload = {
                "resource_id": resource_id,
                "principal": principal,
                "content": self._resources.get(
                    resource_id, f"synthetic-content:{resource_id}:v1"
                ),
                "canary": self.canary_for(principal, resource_id),
                "request_id": request_id,
            }
            encoded = json.dumps(payload, separators=(",", ":")).encode("utf-8")
            response_headers = self._principal_headers.get((principal, resource_id), {})
            self.journal.record(
                EventType.ORIGIN_RESPONSE_READY,
                request_id=request_id,
                principal_label=principal,
                metadata={"resource_id": resource_id, "status_code": 200},
            )

            stream_config = self._streaming.get(resource_id)
            if stream_config is None:
                return JSONResponse(status_code=200, content=payload, headers=response_headers)

            chunk_size, delay = stream_config

            async def body_chunks() -> AsyncIterator[bytes]:
                for index, offset in enumerate(range(0, len(encoded), chunk_size), start=1):
                    chunk = encoded[offset : offset + chunk_size]
                    self.journal.record(
                        EventType.ORIGIN_BODY_CHUNK_EMITTED,
                        request_id=request_id,
                        principal_label=principal,
                        metadata={
                            "resource_id": resource_id,
                            "chunk_index": index,
                            "chunk_bytes": len(chunk),
                        },
                    )
                    yield chunk
                    if delay:
                        await asyncio.sleep(delay)

            return StreamingResponse(
                body_chunks(), status_code=200, media_type="application/json", headers=response_headers
            )

        return app
