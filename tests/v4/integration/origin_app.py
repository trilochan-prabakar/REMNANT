"""Loopback-only controlled origin for real proxy integration experiments."""
from __future__ import annotations

import asyncio
import time
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

app = FastAPI(docs_url=None, redoc_url=None)


class OriginState:
    def __init__(self) -> None:
        self.gate = asyncio.Event()
        self.gate.set()
        self.observations: list[dict[str, Any]] = []
        self.condition = asyncio.Condition()

    async def reset(self) -> None:
        async with self.condition:
            self.observations.clear()
            self.gate.clear()
            self.condition.notify_all()

    async def release(self) -> None:
        self.gate.set()

    async def record(self, item: dict[str, Any]) -> dict[str, Any]:
        async with self.condition:
            recorded = {**item, "origin_request_id": f"origin-{len(self.observations) + 1}"}
            self.observations.append(recorded)
            self.condition.notify_all()
            return recorded

    async def snapshot(self) -> list[dict[str, Any]]:
        async with self.condition:
            return list(self.observations)


state = OriginState()


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "component": "prism-controlled-origin"}


@app.post("/__control/reset")
async def control_reset() -> dict[str, str]:
    await state.reset()
    return {"status": "held"}


@app.post("/__control/release")
async def control_release() -> dict[str, str]:
    await state.release()
    return {"status": "released"}


@app.get("/__control/observations")
async def control_observations() -> list[dict[str, Any]]:
    return await state.snapshot()


@app.get("/__control/wait")
async def control_wait(minimum: int = 1, timeout: float = 5.0) -> dict[str, Any]:
    if type(minimum) is not int or not 1 <= minimum <= 128:
        raise HTTPException(status_code=400, detail="minimum must be 1-128")
    if not 0.1 <= timeout <= 10:
        raise HTTPException(status_code=400, detail="timeout must be 0.1-10 seconds")
    try:
        async with state.condition:
            await asyncio.wait_for(
                state.condition.wait_for(lambda: len(state.observations) >= minimum),
                timeout=timeout,
            )
        reached = True
    except TimeoutError:
        reached = False
    return {"reached": reached, "count": len(await state.snapshot())}


@app.get("/resource/{resource_id}")
async def resource(
    resource_id: str,
    x_remnant_principal: str | None = Header(default=None, alias="X-REMNANT-PRINCIPAL"),
    x_remnant_cacheable: str | None = Header(default=None, alias="X-REMNANT-CACHEABLE"),
    authorization: str | None = Header(default=None),
    cache_revalidate: str | None = Header(default=None, alias="X-Cache-Revalidate"),
    x_remnant_vary: str | None = Header(default=None, alias="X-REMNANT-VARY"),
    x_remnant_cookie: str | None = Header(default=None, alias="X-REMNANT-COOKIE"),
    request: Request = None,
):
    if not resource_id or len(resource_id) > 128 or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._:-" for c in resource_id):
        raise HTTPException(status_code=400, detail="invalid resource id")
    principal = x_remnant_principal
    if principal is None and authorization:
        prefix = "Bearer prism-"
        if not authorization.startswith(prefix):
            raise HTTPException(status_code=401, detail="invalid synthetic credential")
        principal = authorization[len(prefix):]
    if not principal or len(principal) > 64 or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._:-" for c in principal):
        raise HTTPException(status_code=400, detail="invalid synthetic principal")
    if x_remnant_cacheable not in {None, "true"}:
        raise HTTPException(status_code=400, detail="invalid synthetic cacheability flag")
    if x_remnant_vary not in {None, "true"} or x_remnant_cookie not in {None, "true"}:
        raise HTTPException(status_code=400, detail="invalid synthetic response control flag")

    observation = await state.record(
        {
            "resource_id": resource_id,
            "principal": principal,
            "authorization_present": bool(authorization),
            "cacheable": x_remnant_cacheable == "true",
            "cache_revalidate_header_present": cache_revalidate is not None,
            "vary_enabled": x_remnant_vary == "true",
            "cookie_enabled": x_remnant_cookie == "true",
            "arrival_monotonic_ns": time.monotonic_ns(),
        }
    )
    await state.gate.wait()
    vary_value = request.headers.get("x-remnant-variant", "") if request is not None else ""
    payload = {
        "resource_id": resource_id,
        "principal": principal,
        "request_id": observation["origin_request_id"],
        "canary": f"PRISM-CANARY::{principal}::{observation['origin_request_id']}",
    }
    headers = {
        "Cache-Control": (
            "public, max-age=60"
            if x_remnant_cacheable == "true"
            else "private, no-store"
        ),
        "Content-Type": "application/json",
    }
    if x_remnant_vary == "true":
        payload["vary_value"] = vary_value
        headers["Vary"] = "X-REMNANT-VARIANT"
    if x_remnant_cookie == "true":
        headers["Set-Cookie"] = f"session={principal}; HttpOnly; SameSite=Lax"
    stable_payload = {key: value for key, value in payload.items() if key not in {"request_id", "canary"}}
    etag = '"' + __import__("hashlib").sha256(
        __import__("json").dumps(stable_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest() + '"'
    headers["ETag"] = etag
    if request is not None and request.headers.get("if-none-match") == etag:
        return JSONResponse(status_code=304, content=None, headers=headers)
    return JSONResponse(status_code=200, content=payload, headers=headers)
