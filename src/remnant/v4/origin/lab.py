"""A controlled FastAPI origin for synthetic principal-isolation experiments."""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import secrets
from dataclasses import dataclass, field
from typing import Callable
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse

from remnant.v4.core.events import EventJournal, EventType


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
    _grants: dict[str, set[str]] = field(default_factory=dict, repr=False)
    _resources: dict[str, str] = field(default_factory=dict, repr=False)
    _observations: list[OriginObservation] = field(default_factory=list, repr=False)
    _canary_key: bytes = field(default_factory=lambda: secrets.token_bytes(32), repr=False)
    response_delay_seconds: float = 0.0

    def __post_init__(self) -> None:
        self._validate_delay(self.response_delay_seconds)

    @staticmethod
    def _validate_label(value: str, field_name: str) -> str:
        if not isinstance(value, str) or not value.strip() or len(value) > 128:
            raise ValueError(f"{field_name} must be 1-128 non-whitespace characters")
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
            raise ValueError(f"{field_name} must not contain control characters")
        return value

    @staticmethod
    def _validate_delay(value: float) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 10:
            raise ValueError("response_delay_seconds must be between 0 and 10")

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

    def set_response_delay(self, seconds: float) -> None:
        self._validate_delay(seconds)
        self.response_delay_seconds = float(seconds)

    def is_authorized(self, principal: str, resource_id: str) -> bool:
        return resource_id in self._grants.get(principal, set())

    def canary_for(self, principal: str, resource_id: str) -> str:
        """Return a stable, synthetic canary; callers must not persist its value."""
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
            if self.response_delay_seconds:
                await asyncio.sleep(self.response_delay_seconds)

            allowed = self.is_authorized(principal, resource_id)
            status = 200 if allowed else 403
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
                return JSONResponse(status_code=403, content={"error": "forbidden", "request_id": request_id})

            content = self._resources.get(resource_id, f"synthetic-content:{resource_id}:v1")
            canary = self.canary_for(principal, resource_id)
            self.journal.record(
                EventType.ORIGIN_RESPONSE_READY,
                request_id=request_id,
                principal_label=principal,
                metadata={"resource_id": resource_id, "status_code": 200},
            )
            return {
                "resource_id": resource_id,
                "principal": principal,
                "content": content,
                "canary": canary,
                "request_id": request_id,
            }

        return app
