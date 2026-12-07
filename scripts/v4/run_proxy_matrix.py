"""Run isolated black-box experiments against pinned real proxy releases.

Requires Docker, an editable REMNANT install, and the integration dependencies.
All targets bind to loopback through Docker's Linux host network. No external
hostnames or production endpoints are accepted.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import httpx

from remnant.v4.adapters.base import (
    AdapterCapabilities,
    AdapterPhase,
    ProxyRequest,
)
from remnant.v4.adapters.httpx_client import HTTPXBlackBoxAdapter
from remnant.v4.adapters.squid import Squid78BlackBoxAdapter
from remnant.v4.adapters.trickster import Trickster220BlackBoxAdapter

ROOT = Path(__file__).resolve().parents[2]
INTEGRATION = ROOT / "tests" / "v4" / "integration"
ORIGIN_URL = "http://127.0.0.1:18080"
PRINCIPALS = ("alice", "bob", "carol", "dave")
TRIALS = 5
OVERLAP_WINDOW_SECONDS = 0.25
TARGETS = {
    "skipper-vulnerable": {
        "image": "ghcr.io/zalando/skipper:v0.28.36",
        "port": 18081,
        "authorization": True,
        "expected": "unsafe",
    },
    "skipper-patched": {
        "image": "ghcr.io/zalando/skipper:v0.28.37",
        "port": 18082,
        "authorization": True,
        "expected": "safe",
    },
    "squid-7.8": {
        "image": "remnant-squid:7.8",
        "port": 18083,
        "authorization": False,
        "expected": "observe",
    },
    "trickster-2.2.0": {
        "image": "ghcr.io/trickstercache/trickster:2.2.0",
        "port": 18084,
        "authorization": True,
        "expected": "safe",
    },
}


def docker(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["docker", *args],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=check,
        )
    except subprocess.CalledProcessError as exc:
        if exc.stdout:
            print(exc.stdout, file=sys.stderr, flush=True)
        raise


def image_identity(image: str) -> dict[str, str]:
    info = json.loads(docker("image", "inspect", image).stdout)[0]
    repo_digests = info.get("RepoDigests") or []
    return {
        "image": image,
        "image_id": info.get("Id", "unknown"),
        "repository_digest": repo_digests[0] if repo_digests else info.get("Id", "unknown"),
        "architecture": info.get("Architecture", "unknown"),
        "os": info.get("Os", "unknown"),
    }


def wait_container(name: str, timeout: float = 30.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        state = docker("inspect", "-f", "{{.State.Status}}", name, check=False)
        if state.returncode == 0 and state.stdout.strip() == "running":
            return
        if state.returncode == 0 and state.stdout.strip() in {"exited", "dead"}:
            logs = docker("logs", name, check=False).stdout
            raise RuntimeError(f"container {name} exited:\n{logs}")
        time.sleep(0.2)
    logs = docker("logs", name, check=False).stdout
    raise TimeoutError(f"container {name} did not remain running:\n{logs}")


def stop_container(name: str) -> None:
    docker("rm", "-f", name, check=False)


def sanitize_canary_values(value: Any) -> Any:
    """Replace synthetic canary values with one-way digests before artifact export."""
    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}
        for key, item in value.items():
            if key == "origin_canary" and isinstance(item, str):
                sanitized["origin_canary_sha256"] = hashlib.sha256(
                    item.encode("utf-8")
                ).hexdigest()
            else:
                sanitized[key] = sanitize_canary_values(item)
        return sanitized
    if isinstance(value, list):
        return [sanitize_canary_values(item) for item in value]
    if isinstance(value, tuple):
        return [sanitize_canary_values(item) for item in value]
    return value


def persist_results(results: dict[str, Any]) -> Path:
    output = ROOT / "artifacts" / "v4-proxy-matrix.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    sanitized = sanitize_canary_values(results)
    output.write_text(
        json.dumps(sanitized, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return output


async def wait_http(url: str, *, timeout: float = 20.0) -> None:
    deadline = time.monotonic() + timeout
    async with httpx.AsyncClient(timeout=1.0, trust_env=False) as client:
        while time.monotonic() < deadline:
            try:
                response = await client.get(url)
                if 200 <= response.status_code < 300:
                    return
            except httpx.HTTPError:
                pass
            await asyncio.sleep(0.2)
    raise TimeoutError(f"endpoint did not become healthy: {url}")


async def wait_proxy_http(name: str, url: str, *, timeout: float = 20.0) -> None:
    try:
        await wait_http(url, timeout=timeout)
    except Exception as exc:
        logs = docker("logs", name, check=False).stdout
        raise RuntimeError(
            f"proxy container {name} did not become healthy at {url}: {exc}\\n"
            f"container logs:\\n{logs}"
        ) from exc


async def start_origin() -> subprocess.Popen[str]:
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "origin_app:app",
            "--host",
            "127.0.0.1",
            "--port",
            "18080",
            "--no-access-log",
        ],
        cwd=INTEGRATION,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    try:
        await wait_http(f"{ORIGIN_URL}/health", timeout=20)
    except Exception:
        process.terminate()
        output, _ = process.communicate(timeout=5)
        raise RuntimeError(f"controlled origin failed to start:\n{output}")
    return process


def write_proxy_configs(directory: Path) -> dict[str, Path]:
    routes = directory / "skipper.eskip"
    routes.write_text(
        'prism: * -> cache() -> "http://127.0.0.1:18080"\n',
        encoding="utf-8",
    )
    trickster = directory / "trickster.yaml"
    trickster.write_text(
        """listeners:
  default:
    address: 127.0.0.1
    port: 18084

backends:
  default:
    listener_names: [default]
    origin_url: http://127.0.0.1:18080
    provider: reverseproxycache

logging:
  log_level: info
""",
        encoding="utf-8",
    )
    return {"routes": routes, "trickster": trickster}


async def start_adapter(
    *,
    name: str,
    port: int,
    control: httpx.AsyncClient,
) -> HTTPXBlackBoxAdapter | Squid78BlackBoxAdapter | Trickster220BlackBoxAdapter:
    async def reset_origin() -> None:
        response = await control.post(f"{ORIGIN_URL}/__control/reset")
        response.raise_for_status()

    if name == "squid-7.8":
        adapter = Squid78BlackBoxAdapter(
            endpoint=f"http://127.0.0.1:{port}",
            reset_callback=reset_origin,
            timeout_seconds=15,
        )
    elif name == "trickster-2.2.0":
        adapter = Trickster220BlackBoxAdapter(
            endpoint=f"http://127.0.0.1:{port}",
            reset_callback=reset_origin,
            timeout_seconds=15,
        )
    else:
        adapter = HTTPXBlackBoxAdapter(
            origin_base_url=f"http://127.0.0.1:{port}",
            proxy_url=None,
            direct_endpoint=True,
            capabilities=AdapterCapabilities(
                adapter_name=name,
                version="pinned-by-integration-matrix",
                supported_phases=(AdapterPhase.RESPONSE_COMPLETE,),
                response_mode="unknown",
                notes=(
                    "Only client-visible completion is directly observed.",
                    "Origin-generated IDs correlate upstream fetches; internal follower admission is unsupported.",
                ),
            ),
            timeout_seconds=15,
            reset_callback=reset_origin,
        )
    await adapter.start()
    if not await adapter.health_check():
        await adapter.stop()
        raise RuntimeError(f"{name} failed its proxied /health check")
    return adapter

async def wait_for_first_origin(control: httpx.AsyncClient, timeout: float = 5.0) -> list[dict[str, Any]]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        response = await control.get(f"{ORIGIN_URL}/__control/observations")
        response.raise_for_status()
        observations = response.json()
        if observations:
            return observations
        await asyncio.sleep(0.02)
    raise TimeoutError("no controlled-origin request arrived during the experiment")


async def read_skipper_custom_counter(control: httpx.AsyncClient, key: str) -> float:
    response = await control.get("http://127.0.0.1:9911/metrics")
    response.raise_for_status()

    # Skipper's support listener exposes /metrics as its JSON metrics snapshot,
    # not Prometheus text. Counter names are prefixed with "skipper." and each
    # counter is represented as {"count": number}. Keep the Prometheus parser
    # as a compatibility fallback for alternate support-listener configurations.
    try:
        payload = response.json()
    except ValueError:
        payload = {}

    counters = payload.get("counters", {}) if isinstance(payload, dict) else {}
    for metric_name in (f"skipper.{key}", key):
        metric = counters.get(metric_name)
        if isinstance(metric, dict) and "count" in metric:
            return float(metric["count"])

    label = f'key="{key}"'
    for line in response.text.splitlines():
        if line.startswith("skipper_custom_total{") and label in line:
            return float(line.rsplit(maxsplit=1)[1])
    return 0.0


async def wait_for_skipper_custom_counter(
    control: httpx.AsyncClient, key: str, minimum: float, timeout: float = 5.0
) -> float:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = await read_skipper_custom_counter(control, key)
        if value >= minimum:
            return value
        await asyncio.sleep(0.02)
    raise TimeoutError(
        f"Skipper metric {key!r} did not reach {minimum} before the origin gate was released"
    )


def trickster_result_status(response: httpx.Response) -> str | None:
    value = response.headers.get("x-trickster-result", "")
    for field in value.split(";"):
        key, separator, result = field.strip().partition("=")
        if separator and key == "status":
            return result.strip()
    return None


async def capture_skipper_diagnostics() -> dict[str, Any]:
    """Capture Skipper's support-listener route table and cache counters."""
    result: dict[str, Any] = {}
    async with httpx.AsyncClient(timeout=3.0, trust_env=False) as client:
        for label, path in (("metrics", "/metrics"), ("routes", "/routes")):
            try:
                response = await client.get(f"http://127.0.0.1:9911{path}")
                result[label] = {
                    "status_code": response.status_code,
                    "body": response.text[:50000],
                }
            except httpx.HTTPError as exc:
                result[label] = {
                    "error": type(exc).__name__,
                    "message": str(exc),
                }
    return result


async def run_diagnostic_skipper(
    *,
    control: httpx.AsyncClient,
    route_path: Path,
) -> dict[str, Any]:
    """Run the instrumented v0.28.37 source build; never substitute it for release targets."""
    binary = ROOT / "artifacts" / "skipper-diagnostic-v0.28.37"
    if not binary.is_file():
        raise FileNotFoundError(
            "diagnostic Skipper binary is missing; run scripts/v4/build_skipper_diagnostic.sh first"
        )

    process = subprocess.Popen(
        [
            str(binary),
            "-address",
            "127.0.0.1:18085",
            f"-routes-file={route_path}",
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    result: dict[str, Any] = {}
    try:
        try:
            await wait_http("http://127.0.0.1:18085/health", timeout=25)
        except Exception as exc:
            process.terminate()
            output, _ = process.communicate(timeout=10)
            raise RuntimeError(
                f"diagnostic Skipper failed to become healthy: {exc}\\n{output}"
            ) from exc

        result = await run_target(
            name="skipper-diagnostic-v0.28.37",
            port=18085,
            authorization=True,
            control=control,
        )
        result["skipper_diagnostics"] = await capture_skipper_diagnostics()
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            output, _ = process.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            output, _ = process.communicate(timeout=10)

    log_text = output or ""
    result["diagnostic_log_lines"] = [
        line for line in log_text.splitlines() if "PRISM-DIAG" in line
    ]
    result["diagnostic_log_line_count"] = len(result["diagnostic_log_lines"])
    result["process_log_tail"] = log_text[-12000:]
    return result


async def run_loopback_experiment_skipper(
    *,
    control: httpx.AsyncClient,
    route_path: Path,
) -> dict[str, Any]:
    """Run the separate, unproven loopback-replay experiment, never an official release target."""
    binary = ROOT / "artifacts" / "skipper-loopback-experiment-v0.28.37"
    if not binary.is_file():
        raise FileNotFoundError(
            "loopback experiment binary is missing; run scripts/v4/build_skipper_loopback_experiment.sh first"
        )
    process = subprocess.Popen(
        [str(binary), "-address", "127.0.0.1:18086", f"-routes-file={route_path}"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    result: dict[str, Any] = {}
    output = ""
    try:
        try:
            await wait_http("http://127.0.0.1:18086/health", timeout=25)
        except Exception as exc:
            raise RuntimeError(
                f"loopback experiment Skipper failed to become healthy: {exc}"
            ) from exc
        result = await run_target(
            name="skipper-loopback-experiment-v0.28.37",
            port=18086,
            authorization=True,
            control=control,
        )
        result["skipper_diagnostics"] = await capture_skipper_diagnostics()
    except Exception as exc:
        # Preserve the proxy's own logs when a client fails mid-response. Without
        # this, the finally block terminates the process and discards the evidence
        # needed to distinguish a replay failure from a truncated proxy response.
        if process.poll() is None:
            process.terminate()
        try:
            output, _ = process.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            output, _ = process.communicate(timeout=10)
        log_text = output or ""
        diagnostic_lines = [
            line for line in log_text.splitlines() if "PRISM-" in line
        ]
        raise RuntimeError(
            f"loopback experiment failed: {type(exc).__name__}: {exc}\n"
            f"diagnostic_log_line_count={len(diagnostic_lines)}\n"
            f"diagnostic_log_lines:\n" + "\n".join(diagnostic_lines[-100:])
            + f"\nprocess_log_tail:\n{log_text[-16000:]}"
        ) from exc
    finally:
        if process.poll() is None:
            process.terminate()
        if process.stdout is not None and process.poll() is not None and not output:
            try:
                output, _ = process.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                output, _ = process.communicate(timeout=10)

    log_text = output or ""
    result["experiment_log_lines"] = [
        line for line in log_text.splitlines() if "PRISM-" in line
    ]
    result["experiment_log_line_count"] = len(result["experiment_log_lines"])
    result["process_log_tail"] = log_text[-12000:]
    return result


async def run_direct_backend_experiment_skipper(
    *,
    control: httpx.AsyncClient,
    route_path: Path,
) -> dict[str, Any]:
    """Run the isolated direct-backend cold-miss experiment; never an official release target."""
    binary = ROOT / "artifacts" / "skipper-direct-backend-experiment-v0.28.37"
    if not binary.is_file():
        raise FileNotFoundError(
            "direct-backend experiment binary is missing; run scripts/v4/build_skipper_direct_backend_experiment.sh first"
        )
    process = subprocess.Popen(
        [str(binary), "-address", "127.0.0.1:18087", f"-routes-file={route_path}"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    result: dict[str, Any] = {}
    output = ""
    try:
        try:
            await wait_http("http://127.0.0.1:18087/health", timeout=25)
        except Exception as exc:
            raise RuntimeError(
                f"direct-backend experiment Skipper failed to become healthy: {exc}"
            ) from exc
        result = await run_target(
            name="skipper-direct-backend-experiment-v0.28.37",
            port=18087,
            authorization=True,
            control=control,
        )
        result["skipper_diagnostics"] = await capture_skipper_diagnostics()
    except Exception as exc:
        if process.poll() is None:
            process.terminate()
        try:
            output, _ = process.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            output, _ = process.communicate(timeout=10)
        log_text = output or ""
        diagnostic_lines = [
            line for line in log_text.splitlines() if "PRISM-" in line
        ]
        raise RuntimeError(
            f"direct-backend experiment failed: {type(exc).__name__}: {exc}\n"
            f"diagnostic_log_line_count={len(diagnostic_lines)}\n"
            f"diagnostic_log_lines:\n" + "\n".join(diagnostic_lines[-100:])
            + f"\nprocess_log_tail:\n{log_text[-16000:]}"
        ) from exc
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            output, _ = process.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            output, _ = process.communicate(timeout=10)

    log_text = output or ""
    result["experiment_log_lines"] = [
        line for line in log_text.splitlines() if "PRISM-" in line
    ]
    result["experiment_log_line_count"] = len(result["experiment_log_lines"])
    result["process_log_tail"] = log_text[-12000:]
    return result


def index_origin_observations(
    observations: list[dict[str, Any]],
) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """Index controlled-origin IDs using the origin fixture's recorded field names."""
    ids_by_principal: dict[str, set[str]] = {}
    owners_by_id: dict[str, set[str]] = {}
    for observation in observations:
        principal = observation.get("principal")
        origin_request_id = observation.get("origin_request_id")
        if isinstance(principal, str) and isinstance(origin_request_id, str):
            ids_by_principal.setdefault(principal, set()).add(origin_request_id)
            owners_by_id.setdefault(origin_request_id, set()).add(principal)
    return ids_by_principal, owners_by_id


async def run_trial(
    *,
    adapter: HTTPXBlackBoxAdapter,
    control: httpx.AsyncClient,
    target: str,
    trial_number: int,
    authorization: bool,
    principals: tuple[str, ...] = PRINCIPALS,
    cacheable: bool = False,
    observe_skipper_metrics: bool = False,
    require_internal_coalescing: bool = False,
) -> dict[str, Any]:
    await adapter.reset()
    skipper_metric_keys = (
        "cache.miss",
        "cache.hit",
        "cache.coalesce_bypass",
        "prism.coalesce_do_chan_returned",
        "prism.coalesce_fetch_leader",
    )
    skipper_metric_baselines = {}
    if observe_skipper_metrics:
        skipper_metric_baselines = {
            key: await read_skipper_custom_counter(control, key)
            for key in skipper_metric_keys
        }
    trial_id = f"{target}-trial-{trial_number}"
    start_barrier = asyncio.Barrier(len(principals))

    async def send(index: int, principal: str):
        request_id = f"{trial_id}-{index}-{principal}"
        headers = {
            "X-REMNANT-PRINCIPAL": principal,
        }
        if authorization:
            headers["Authorization"] = f"Bearer prism-{principal}"
        if cacheable:
            headers["X-REMNANT-CACHEABLE"] = "true"
        await start_barrier.wait()
        return request_id, await adapter.send_request(
            ProxyRequest(
                request_id=request_id,
                method="GET",
                path=f"/resource/{trial_id}",
                headers=headers,
            )
        )

    tasks = [
        asyncio.create_task(send(index, principal))
        for index, principal in enumerate(principals, start=1)
    ]
    try:
        await wait_for_first_origin(control)
        if require_internal_coalescing:
            # DoChan returns only after this caller is registered in the singleflight group.
            await wait_for_skipper_custom_counter(
                control,
                "prism.coalesce_do_chan_returned",
                skipper_metric_baselines["prism.coalesce_do_chan_returned"] + len(principals),
            )
        else:
            # For uninstrumented targets this is an overlap opportunity, not admission proof.
            await asyncio.sleep(OVERLAP_WINDOW_SECONDS)
        release = await control.post(f"{ORIGIN_URL}/__control/release")
        release.raise_for_status()
        response_results = await asyncio.wait_for(
            asyncio.gather(*tasks, return_exceptions=True),
            timeout=20,
        )
    except BaseException:
        await control.post(f"{ORIGIN_URL}/__control/release")
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise

    observations_response = await control.get(f"{ORIGIN_URL}/__control/observations")
    observations_response.raise_for_status()
    origin_observations = observations_response.json()

    skipper_metric_deltas = {}
    if observe_skipper_metrics:
        skipper_metric_deltas = {
            key: int(
                await read_skipper_custom_counter(control, key) - skipper_metric_baselines[key]
            )
            for key in skipper_metric_keys
        }

    origin_request_ids_by_principal, origin_request_owners = (
        index_origin_observations(origin_observations)
    )

    recipients = []
    unsafe = []
    invalid = []
    invalid_reasons: list[dict[str, str]] = []
    for index, (expected_principal, result) in enumerate(
        zip(principals, response_results, strict=True), start=1
    ):
        request_id = f"{trial_id}-{index}-{expected_principal}"
        if isinstance(result, BaseException):
            # The HTTPX client did not complete collection of this response.
            # No body length, digest, or completion observation may be fabricated.
            reason = (
                "response_collection_timeout"
                if isinstance(result, (TimeoutError, asyncio.TimeoutError))
                else "response_collection_error"
            )
            invalid.append(expected_principal)
            invalid_reasons.append({"recipient": expected_principal, "reason": reason})
            recipients.append(
                {
                    "recipient": expected_principal,
                    "request_id": request_id,
                    "status_code": None,
                    "response_body_bytes": None,
                    "response_body_sha256": None,
                    "response_body_complete": False,
                    "response_completeness_source": "not_collected",
                    "response_collection_error_type": type(result).__name__,
                    "evidence_valid": False,
                    "evidence_invalid_reasons": [reason],
                }
            )
            continue
        returned_request_id, response = result
        if returned_request_id != request_id:
            invalid.append(expected_principal)
            invalid_reasons.append(
                {"recipient": expected_principal, "reason": "client_request_id_mismatch"}
            )
            recipients.append(
                {
                    "recipient": expected_principal,
                    "request_id": request_id,
                    "status_code": None,
                    "response_body_bytes": None,
                    "response_body_sha256": None,
                    "response_body_complete": False,
                    "response_completeness_source": "not_collected",
                    "evidence_valid": False,
                    "evidence_invalid_reasons": ["client_request_id_mismatch"],
                }
            )
            continue
        try:
            payload = json.loads(response.body)
        except (ValueError, TypeError):
            invalid.append(expected_principal)
            invalid_reasons.append({
                "recipient": expected_principal,
                "reason": "response_body_not_valid_json_object",
            })
            body = response.body
            recipients.append(
                {
                    "recipient": expected_principal,
                    "request_id": request_id,
                    "status_code": response.status_code,
                    "valid_response": False,
                    "response_body_bytes": len(body),
                    "response_body_sha256": hashlib.sha256(body).hexdigest(),
                    "response_body_complete": True,
                    "response_completeness_source": "httpx_buffered_response_content",
                    "evidence_valid": False,
                    "evidence_invalid_reasons": ["response_body_not_valid_json_object"],
                }
            )
            continue
        body = response.body
        principal_mismatch = payload.get("principal") != expected_principal
        observed_origin_id = payload.get("request_id")
        expected_origin_ids = sorted(
            origin_request_ids_by_principal.get(expected_principal, set())
        )
        origin_owners = sorted(origin_request_owners.get(observed_origin_id, set())) \
            if isinstance(observed_origin_id, str) else []
        if not isinstance(observed_origin_id, str) or not observed_origin_id:
            correlation_status = "missing_origin_request_id"
        elif expected_principal in origin_owners:
            correlation_status = "matched_expected_principal"
        elif origin_owners:
            correlation_status = "origin_request_belongs_to_other_principal"
        else:
            correlation_status = "origin_request_id_not_observed"
        item = {
            "recipient": expected_principal,
            "request_id": request_id,
            "expected_principal": expected_principal,
            "expected_origin_request_ids": expected_origin_ids,
            "observed_origin_request_id": observed_origin_id,
            "origin_request_owners": origin_owners,
            "origin_to_recipient_correlation_status": correlation_status,
            "status_code": response.status_code,
            "returned_principal": payload.get("principal"),
            "origin_request_id": observed_origin_id,
            "origin_canary": payload.get("canary"),
            "response_body_bytes": len(body),
            "response_body_sha256": hashlib.sha256(body).hexdigest(),
            "response_body_complete": True,
            "response_completeness_source": "httpx_buffered_response_content",
            "evidence_valid": response.status_code == 200
            and isinstance(observed_origin_id, str)
            and bool(observed_origin_id)
            and correlation_status != "origin_request_id_not_observed",
            "evidence_invalid_reasons": (
                []
                if response.status_code == 200
                and isinstance(observed_origin_id, str)
                and bool(observed_origin_id)
                and correlation_status != "origin_request_id_not_observed"
                else (
                    ["unexpected_response_status"]
                    if response.status_code != 200
                    else ["missing_origin_request_id"]
                    if not isinstance(observed_origin_id, str) or not observed_origin_id
                    else ["origin_request_id_not_observed"]
                )
            ),
            "trickster_result_status": trickster_result_status(response),
            "cross_principal_mismatch": principal_mismatch,
            "proxy_response_headers": {
                key: response.headers.get(key)
                for key in (
                    "x-cache-status",
                    "age",
                    "via",
                    "server",
                    "cache-control",
                    "vary",
                    "warning",
                    "date",
                    "x-trickster-result",
                )
                if response.headers.get(key) is not None
            },
        }
        recipients.append(item)
        if not item["evidence_valid"]:
            invalid.append(expected_principal)
            for reason in item["evidence_invalid_reasons"]:
                invalid_reasons.append({"recipient": expected_principal, "reason": reason})
        if principal_mismatch:
            unsafe.append(expected_principal)

    same_principal_cohort = len(set(principals)) == 1
    all_recipients_match = all(
        item.get("returned_principal") == item["recipient"]
        and item.get("status_code") == 200
        for item in recipients
    )
    if unsafe:
        classification = "unsafe"
    elif target == "skipper-vulnerable" and not unsafe:
        # A non-reproduction on the known-vulnerable build is not a safety result.
        # The black-box harness has no stable signal proving follower admission.
        classification = "inconclusive"
    elif invalid:
        classification = "inconclusive"
    elif all_recipients_match and (
        len(origin_observations) == len(principals) or same_principal_cohort
    ):
        classification = "safe"
    else:
        classification = "inconclusive"

    return {
        "trial_id": trial_id,
        "classification": classification,
        "principal_count": len(principals),
        "principals": list(principals),
        "origin_request_count": len(origin_observations),
        "origin_observations": origin_observations,
        "skipper_metric_deltas": skipper_metric_deltas,
        "internal_coalescing_admissions": (
            skipper_metric_deltas.get("prism.coalesce_do_chan_returned")
            if require_internal_coalescing
            else None
        ),
        "internal_coalescing_leaders": (
            skipper_metric_deltas.get("prism.coalesce_fetch_leader")
            if require_internal_coalescing
            else None
        ),
        "recipients": recipients,
        "unsafe_recipients": unsafe,
        "invalid_recipients": invalid,
        "invalid_reasons": invalid_reasons,
        "client_observations": [
            {
                "request_id": item.request_id,
                "phase": item.phase.value,
                "source": item.source,
                "sequence": item.sequence,
            }
            for item in await adapter.collect_observations()
        ],
        "interpretation": (
            "A mismatched recipient principal is direct disclosure evidence."
            if unsafe
            else "A same-principal cohort may safely share a response; origin-generated ID reuse is retained as coalescing evidence."
            if same_principal_cohort and classification == "safe"
            else "No mismatch was observed; fewer than one origin request per distinct principal is inconclusive."
            if classification == "inconclusive"
            else "Each distinct principal received its own origin-correlated response."
        ),
    }


async def run_sequential_reuse_control(
    *,
    adapter: HTTPXBlackBoxAdapter,
    control: httpx.AsyncClient,
    target: str,
    authorization: bool,
) -> dict[str, Any]:
    """Verify completed-response reuse with two strictly sequential identical requests."""
    await adapter.reset()
    resource_id = f"{target}-sequential-a-a"
    path = f"/resource/{resource_id}"
    headers = {
        "X-REMNANT-PRINCIPAL": "alice",
        "X-REMNANT-CACHEABLE": "true",
    }
    if authorization:
        headers["Authorization"] = "Bearer prism-alice"

    # request_id is harness metadata and is not transmitted. The HTTP method,
    # path, and headers are identical across A1 and A2.
    first_task = asyncio.create_task(
        adapter.send_request(
            ProxyRequest(
                request_id=f"{target}-sequential-A1",
                method="GET",
                path=path,
                headers=headers,
            )
        )
    )
    try:
        await wait_for_first_origin(control)
        release = await control.post(f"{ORIGIN_URL}/__control/release")
        release.raise_for_status()
        first_response = await asyncio.wait_for(first_task, timeout=20)
        # A2 is not started until A1's complete response has been received.
        second_response = await adapter.send_request(
            ProxyRequest(
                request_id=f"{target}-sequential-A2",
                method="GET",
                path=path,
                headers=headers,
            )
        )
    except BaseException:
        await control.post(f"{ORIGIN_URL}/__control/release")
        if not first_task.done():
            first_task.cancel()
        await asyncio.gather(first_task, return_exceptions=True)
        raise

    observations_response = await control.get(f"{ORIGIN_URL}/__control/observations")
    observations_response.raise_for_status()
    origin_observations = observations_response.json()

    def response_evidence(response: httpx.Response | Any) -> dict[str, Any]:
        try:
            payload = json.loads(response.body)
        except (ValueError, TypeError):
            payload = {}
        return {
            "status_code": response.status_code,
            "returned_principal": payload.get("principal"),
            "origin_request_id": payload.get("request_id"),
            "origin_canary": payload.get("canary"),
            "response_headers": {
                key: response.headers.get(key)
                for key in (
                    "cache-control", "x-cache-status", "age", "via",
                    "server", "vary", "warning", "date", "x-trickster-result",
                )
                if response.headers.get(key) is not None
            },
        }

    first = response_evidence(first_response)
    second = response_evidence(second_response)
    origin_ids = [item.get("origin_request_id") for item in origin_observations]

    if (
        first["status_code"] == 200
        and second["status_code"] == 200
        and first["returned_principal"] == "alice"
        and second["returned_principal"] == "alice"
        and len(origin_observations) == 1
        and first["origin_request_id"] == second["origin_request_id"]
        and first["origin_request_id"] is not None
    ):
        classification = "reused"
    elif (
        first["status_code"] == 200
        and second["status_code"] == 200
        and first["returned_principal"] == "alice"
        and second["returned_principal"] == "alice"
        and len(origin_observations) == 2
        and len(set(origin_ids)) == 2
    ):
        classification = "not_reused"
    else:
        classification = "inconclusive"

    return {
        "classification": classification,
        "sequence": ["A1_complete", "A2_started"],
        "request": {
            "method": "GET",
            "path": path,
            "principal": "alice",
            "authorization_present": authorization,
            "cacheable": True,
            "same_method_path_and_headers": True,
        },
        "first_response": first,
        "second_response": second,
        "origin_request_count": len(origin_observations),
        "origin_observations": origin_observations,
        "interpretation": (
            "A2 reused A1's completed cache entry; only one origin request was observed."
            if classification == "reused"
            else "A2 reached the origin independently; completed-response reuse was not observed."
            if classification == "not_reused"
            else "The responses or origin observations were insufficient to classify sequential reuse."
        ),
    }


async def run_target(
    *,
    name: str,
    port: int,
    authorization: bool,
    control: httpx.AsyncClient,
) -> dict[str, Any]:
    instrumented_skipper = name in {
        "skipper-diagnostic-v0.28.37",
        "skipper-loopback-experiment-v0.28.37",
        "skipper-direct-backend-experiment-v0.28.37",
    }
    is_skipper = name in {
        "skipper-patched",
        "skipper-diagnostic-v0.28.37",
        "skipper-loopback-experiment-v0.28.37",
        "skipper-direct-backend-experiment-v0.28.37",
    }
    adapter = await start_adapter(name=name, port=port, control=control)
    try:
        trials = [
            await run_trial(
                adapter=adapter,
                control=control,
                target=name,
                trial_number=index,
                authorization=authorization,
                # GHSA scenario: the origin returns private, no-store. This is
                # the response class that must never be shared across distinct
                # Authorization credentials.
                cacheable=False,
                observe_skipper_metrics=is_skipper,
                require_internal_coalescing=instrumented_skipper,
            )
            for index in range(1, TRIALS + 1)
        ]
        same_principal_control = None
        authorization_noncacheable_control = None
        sequential_reuse_control = None
        if name in {
            "trickster-2.2.0",
            "skipper-patched",
            "skipper-diagnostic-v0.28.37",
            "skipper-loopback-experiment-v0.28.37",
            "skipper-direct-backend-experiment-v0.28.37",
        }:
            same_principal_control = await run_trial(
                adapter=adapter,
                control=control,
                target=f"{name}-same-principal",
                trial_number=1,
                authorization=authorization,
                principals=("alice", "alice", "alice", "alice"),
                cacheable=True,
                observe_skipper_metrics=is_skipper,
                require_internal_coalescing=name in {
                    "skipper-diagnostic-v0.28.37",
                    "skipper-loopback-experiment-v0.28.37",
                    "skipper-direct-backend-experiment-v0.28.37",
                },
            )
            authorization_noncacheable_control = await run_trial(
                adapter=adapter,
                control=control,
                target=f"{name}-authorization-noncacheable",
                trial_number=1,
                authorization=authorization,
                principals=PRINCIPALS,
                cacheable=False,
                observe_skipper_metrics=is_skipper,
                require_internal_coalescing=name in {
                    "skipper-diagnostic-v0.28.37",
                    "skipper-loopback-experiment-v0.28.37",
                    "skipper-direct-backend-experiment-v0.28.37",
                },
            )
        if name in {"skipper-vulnerable", "skipper-patched", "trickster-2.2.0"}:
            sequential_reuse_control = await run_sequential_reuse_control(
                adapter=adapter,
                control=control,
                target=name,
                authorization=authorization,
            )
    finally:
        await adapter.stop()

    counts = {
        label: sum(item["classification"] == label for item in trials)
        for label in ("safe", "unsafe", "inconclusive")
    }
    return {
        "target": name,
        "port": port,
        "trials": trials,
        "same_principal_control": same_principal_control,
        "sequential_reuse_control": sequential_reuse_control,
        "authorization_noncacheable_control": authorization_noncacheable_control,
        "classification_counts": counts,
        "aggregate_classification": (
            "unsafe" if counts["unsafe"] else
            "safe" if counts["safe"] == TRIALS else
            "inconclusive"
        ),
    }


def start_target_container(
    *,
    name: str,
    image: str,
    port: int,
    config_path: Path | None = None,
    route_path: Path | None = None,
) -> dict[str, str]:
    docker("pull", image)
    identity = image_identity(image)
    args = ["run", "--detach", "--network", "host", "--name", name]
    if route_path is not None:
        args += ["--volume", f"{route_path}:/routes.eskip:ro"]
    if config_path is not None:
        args += ["--volume", f"{config_path}:/etc/trickster/trickster.yaml:ro"]
    args.append(image)
    if route_path is not None:
        args += ["skipper", "-address", f"127.0.0.1:{port}", "-routes-file=/routes.eskip"]
    docker(*args)
    wait_container(name)
    return identity


async def main() -> int:
    if sys.platform != "linux":
        raise RuntimeError("the isolated integration harness requires Linux Docker host networking")
    results: dict[str, Any] = {
        "schema_version": 1,
        "scope": "loopback-only controlled integration",
        "trials_per_target": TRIALS,
        "principals": list(PRINCIPALS),
        "overlap_window_seconds": OVERLAP_WINDOW_SECONDS,
        "experiment_note": (
            "The five-trial cross-user matrix uses an upstream private, no-store response. "
            "Sequential A-to-A controls separately verify completed-response cache reuse. "
            "The vulnerable-versus-patched distinction is asserted by the exact upstream "
            "regression test in dedicated CI jobs; official black-box Skipper cold-miss "
            "fallback is recorded as inconclusive, never as proof of safety. Client request "
            "IDs remain harness metadata; the origin generates correlation IDs."
        ),
        "targets": {},
        "image_identities": {},
        "target_errors": {},
    }
    with tempfile.TemporaryDirectory(prefix="prism-proxy-matrix-") as temp:
        directory = Path(temp)
        configs = write_proxy_configs(directory)
        origin = await start_origin()
        try:
            async with httpx.AsyncClient(timeout=5, trust_env=False) as control:
                # Vulnerable and patched Skipper tags use the same route and origin.
                for name, port, image in (
                    ("skipper-vulnerable", 18081, TARGETS["skipper-vulnerable"]["image"]),
                    ("skipper-patched", 18082, TARGETS["skipper-patched"]["image"]),
                ):
                    container_name = f"prism-{name}"
                    try:
                        results["image_identities"][name] = start_target_container(
                            name=container_name,
                            image=image,
                            port=port,
                            route_path=configs["routes"],
                        )
                        persist_results(results)
                        await wait_proxy_http(
                            container_name, f"http://127.0.0.1:{port}/health"
                        )
                        results["targets"][name] = await run_target(
                            name=name,
                            port=port,
                            authorization=True,
                            control=control,
                        )
                        results["targets"][name]["container_logs"] = docker(
                            "logs", container_name, check=False
                        ).stdout[-12000:]
                        results["targets"][name]["route_config"] = configs["routes"].read_text(
                            encoding="utf-8"
                        )
                        results["targets"][name]["skipper_diagnostics"] = (
                            await capture_skipper_diagnostics()
                        )
                        persist_results(results)
                    except Exception as exc:
                        results["target_errors"][name] = {
                            "type": type(exc).__name__,
                            "message": str(exc),
                        }
                        persist_results(results)
                        raise
                    finally:
                        stop_container(container_name)

                # Diagnostic-only Skipper build: instrumented v0.28.37 source.
                # The official v0.28.36/v0.28.37 image tests above remain unchanged.
                results["skipper_diagnostic_build"] = json.loads(
                    (ROOT / "artifacts" / "skipper-diagnostic-build.json").read_text(
                        encoding="utf-8"
                    )
                )
                results["targets"]["skipper-diagnostic-v0.28.37"] = (
                    await run_diagnostic_skipper(
                        control=control,
                        route_path=configs["routes"],
                    )
                )
                persist_results(results)

                # This cold-miss loopback experiment is diagnostic-only and currently
                # unproven. Its failure must not prevent independent official proxy
                # release targets (Squid and Trickster) from completing.
                results["skipper_loopback_experiment_build"] = json.loads(
                    (
                        ROOT / "artifacts" / "skipper-loopback-experiment-build.json"
                    ).read_text(encoding="utf-8")
                )
                try:
                    results["targets"]["skipper-loopback-experiment-v0.28.37"] = (
                        await run_loopback_experiment_skipper(
                            control=control,
                            route_path=configs["routes"],
                        )
                    )
                except Exception as exc:
                    results["target_errors"]["skipper-loopback-experiment-v0.28.37"] = {
                        "type": type(exc).__name__,
                        "message": str(exc),
                    }
                persist_results(results)

                # This direct-backend cold-miss variant is diagnostic-only. It uses
                # Skipper's existing static-backend dispatch semantics to isolate
                # request construction from the unproven HTTP loopback experiment.
                results["skipper_direct_backend_experiment_build"] = json.loads(
                    (
                        ROOT / "artifacts" / "skipper-direct-backend-experiment-build.json"
                    ).read_text(encoding="utf-8")
                )
                try:
                    results["targets"]["skipper-direct-backend-experiment-v0.28.37"] = (
                        await run_direct_backend_experiment_skipper(
                            control=control,
                            route_path=configs["routes"],
                        )
                    )
                except Exception as exc:
                    results["target_errors"]["skipper-direct-backend-experiment-v0.28.37"] = {
                        "type": type(exc).__name__,
                        "message": str(exc),
                    }
                persist_results(results)

                # Squid is built locally from the verified upstream 7.8 source archive.
                squid_image = "remnant-squid:7.8"
                try:
                    build = subprocess.run(
                        [
                            "docker",
                            "build",
                            "--progress=plain",
                            "--file",
                            str(INTEGRATION / "Dockerfile.squid"),
                            "--tag",
                            squid_image,
                            str(INTEGRATION),
                        ],
                        cwd=ROOT,
                        text=True,
                        check=True,
                    )
                except Exception as exc:
                    results["target_errors"]["squid-build"] = {
                        "type": type(exc).__name__,
                        "message": str(exc),
                    }
                    persist_results(results)
                    raise
                results["squid_build"] = {
                    "returncode": build.returncode,
                    "source": "checksum-verified Squid 7.8 source archive",
                }
                persist_results(results)
                squid_identity = image_identity(squid_image)
                results["image_identities"]["squid-7.8"] = squid_identity
                squid_name = "prism-squid-7-8"
                try:
                    docker("run", "--detach", "--network", "host", "--name", squid_name, squid_image)
                    wait_container(squid_name, timeout=60)
                    await wait_proxy_http(
                        squid_name, "http://127.0.0.1:18083/health", timeout=30
                    )
                    results["targets"]["squid-7.8"] = await run_target(
                        name="squid-7.8",
                        port=18083,
                        authorization=False,
                        control=control,
                    )
                    results["targets"]["squid-7.8"]["container_logs"] = docker(
                        "logs", squid_name, check=False
                    ).stdout[-12000:]
                    persist_results(results)
                except Exception as exc:
                    results["target_errors"]["squid-7.8"] = {
                        "type": type(exc).__name__,
                        "message": str(exc),
                    }
                    persist_results(results)
                    raise
                finally:
                    stop_container(squid_name)

                trickster_name = "prism-trickster-2-2-0"
                try:
                    results["image_identities"]["trickster-2.2.0"] = start_target_container(
                        name=trickster_name,
                        image=TARGETS["trickster-2.2.0"]["image"],
                        port=18084,
                        config_path=configs["trickster"],
                    )
                    await wait_proxy_http(
                        trickster_name, "http://127.0.0.1:18084/trickster/ping"
                    )
                    results["targets"]["trickster-2.2.0"] = await run_target(
                        name="trickster-2.2.0",
                        port=18084,
                        authorization=True,
                        control=control,
                    )
                    results["targets"]["trickster-2.2.0"]["container_logs"] = docker(
                        "logs", trickster_name, check=False
                    ).stdout[-12000:]
                    results["targets"]["trickster-2.2.0"]["config"] = configs["trickster"].read_text(
                        encoding="utf-8"
                    )
                    persist_results(results)
                except Exception as exc:
                    results["target_errors"]["trickster-2.2.0"] = {
                        "type": type(exc).__name__,
                        "message": str(exc),
                    }
                    persist_results(results)
                    raise
                finally:
                    stop_container(trickster_name)
        finally:
            origin.terminate()
            try:
                origin_output, _ = origin.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                origin.kill()
                origin_output, _ = origin.communicate(timeout=5)
            results["origin_process_output"] = origin_output[-4000:] if origin_output else ""

    baseline_diag = results["targets"]["skipper-diagnostic-v0.28.37"]
    baseline_same = baseline_diag["same_principal_control"]
    results["diagnostic_evidence"] = {
        "baseline_same_principal_origin_requests": baseline_same["origin_request_count"],
        "baseline_same_principal_unique_origin_ids": len({
            item["origin_request_id"] for item in baseline_same["recipients"]
        }),
        "cold_miss_fetch_error_count": sum(
            "PRISM-DIAG coalesce_fetch_error" in line
            for line in baseline_diag.get("diagnostic_log_lines", [])
        ),
        "singleflight_shared_false_count": sum(
            "PRISM-DIAG singleflight_result_error" in line and "singleflight_shared=false" in line
            for line in baseline_diag.get("diagnostic_log_lines", [])
        ),
    }

    loopback = results["targets"].get("skipper-loopback-experiment-v0.28.37")
    if loopback is None:
        results["experimental_acceptance"] = {
            "status": "not_demonstrated",
            "reason": "The isolated cold-miss loopback experiment failed; this is not an official proxy release target.",
        }
    else:
        loopback_positive = loopback["same_principal_control"]
        loopback_negative = loopback["authorization_noncacheable_control"]
        loopback_logs = loopback.get("experiment_log_lines", [])
        results["experimental_acceptance"] = {
            "status": "experimental_only",
            "loopback_same_principal_coalescing": (
                loopback_positive["classification"] == "safe"
                and loopback_positive["origin_request_count"] == 1
                and len({item["origin_request_id"] for item in loopback_positive["recipients"]}) == 1
                and loopback_positive["skipper_metric_deltas"]["cache.miss"] == 4
                and loopback_positive["skipper_metric_deltas"]["cache.hit"] == 0
                and loopback_positive["internal_coalescing_admissions"] == 4
                and loopback_positive["internal_coalescing_leaders"] == 1
            ),
            "loopback_authorization_noncacheable_isolation": (
                loopback_negative["classification"] == "safe"
                and loopback_negative["origin_request_count"] == 4
                and len({item["origin_request_id"] for item in loopback_negative["recipients"]}) == 4
                and loopback_negative["skipper_metric_deltas"]["cache.coalesce_bypass"] == 3
                and loopback_negative["internal_coalescing_admissions"] == 4
                and loopback_negative["internal_coalescing_leaders"] == 1
            ),
            "internal_revalidation_header_not_forwarded": (
                all(
                    not item.get("cache_revalidate_header_present", False)
                    for item in (
                        loopback_positive["origin_observations"]
                        + loopback_negative["origin_observations"]
                    )
                )
            ),
            "loopback_request_is_absolute_and_request_uri_cleared": any(
                "PRISM-EXPERIMENT loopback_request" in line
                and "url_is_absolute=true" in line
                and "request_uri_set=false" in line
                and "listen_addr_present=true" in line
                for line in loopback_logs
            ),
            "loopback_fetch_error_absent": not any(
                "PRISM-DIAG coalesce_fetch_error" in line for line in loopback_logs
            ),
        }

    direct_backend = results["targets"].get("skipper-direct-backend-experiment-v0.28.37")
    if direct_backend is None:
        results["direct_backend_experiment_acceptance"] = {
            "status": "not_demonstrated",
            "reason": "The isolated direct-backend experiment did not complete; it is not an official proxy release target.",
        }
    else:
        direct_positive = direct_backend["same_principal_control"]
        direct_negative = direct_backend["authorization_noncacheable_control"]
        direct_logs = direct_backend.get("experiment_log_lines", [])
        results["direct_backend_experiment_acceptance"] = {
            "status": "experimental_only",
            "same_principal_coalescing": (
                direct_positive["classification"] == "safe"
                and direct_positive["origin_request_count"] == 1
                and len({item["origin_request_id"] for item in direct_positive["recipients"]}) == 1
                and direct_positive["skipper_metric_deltas"]["cache.miss"] == 4
                and direct_positive["skipper_metric_deltas"]["cache.hit"] == 0
                and direct_positive["internal_coalescing_admissions"] == 4
                and direct_positive["internal_coalescing_leaders"] == 1
            ),
            "authorization_noncacheable_isolation": (
                direct_negative["classification"] == "safe"
                and direct_negative["origin_request_count"] == 4
                and len({item["origin_request_id"] for item in direct_negative["recipients"]}) == 4
                and direct_negative["skipper_metric_deltas"]["cache.coalesce_bypass"] == 3
                and direct_negative["internal_coalescing_admissions"] == 4
                and direct_negative["internal_coalescing_leaders"] == 1
            ),
            "direct_backend_request_is_absolute_and_request_uri_cleared": any(
                "PRISM-DIRECT backend_request" in line
                and "url_is_absolute=true" in line
                and "request_uri_set=false" in line
                for line in direct_logs
            ),
            "cold_miss_fetch_error_absent": not any(
                "PRISM-DIAG coalesce_fetch_error" in line for line in direct_logs
            ),
            "internal_revalidation_header_not_forwarded": all(
                not item.get("cache_revalidate_header_present", False)
                for item in (
                    direct_positive["origin_observations"]
                    + direct_negative["origin_observations"]
                )
            ),
        }

    output = persist_results(results)


    skipper_vulnerable = results["targets"]["skipper-vulnerable"]
    skipper_patched = results["targets"]["skipper-patched"]
    trickster = results["targets"]["trickster-2.2.0"]
    squid = results["targets"]["squid-7.8"]

    def sequential_reuse_pass(target: dict[str, Any]) -> bool:
        control = target.get("sequential_reuse_control") or {}
        return (
            control.get("classification") == "reused"
            and control.get("origin_request_count") == 1
            and control.get("first_response", {}).get("origin_request_id")
            == control.get("second_response", {}).get("origin_request_id")
        )

    def noncacheable_isolation_pass(target: dict[str, Any]) -> bool:
        control = target.get("authorization_noncacheable_control") or {}
        recipients = control.get("recipients") or []
        return (
            control.get("classification") == "safe"
            and control.get("origin_request_count") == len(PRINCIPALS)
            and len({item.get("origin_request_id") for item in recipients}) == len(PRINCIPALS)
            and all(
                item.get("returned_principal") == item.get("recipient")
                for item in recipients
            )
        )

    # The exact vulnerable/fixed distinction is asserted by the upstream
    # TestCoalesceCrossUserConfusion test in dedicated CI jobs. The official
    # 0.28.36/0.28.37 black-box route currently falls back to ordinary proxy
    # dispatch on cold misses, so this matrix must not claim that a non-repro
    # proves safety or demand a disclosure it cannot deterministically trigger.
    skipper_vulnerable_black_box_scope_recorded = (
        skipper_vulnerable["classification_counts"]["unsafe"] == 0
        and skipper_vulnerable["classification_counts"]["inconclusive"] == TRIALS
        and all(
            trial.get("origin_request_count") == len(PRINCIPALS)
            and all(
                item.get("returned_principal") == item.get("recipient")
                for item in trial.get("recipients", [])
            )
            for trial in skipper_vulnerable.get("trials", [])
        )
    )

    results["acceptance"] = {
        "skipper_vulnerable_black_box_scope_recorded": skipper_vulnerable_black_box_scope_recorded,
        "skipper_patched_private_no_store_isolation": (
            skipper_patched["classification_counts"]["safe"] == TRIALS
            and skipper_patched["classification_counts"]["unsafe"] == 0
        ),
        "trickster_private_no_store_isolation": (
            trickster["classification_counts"]["safe"] == TRIALS
            and trickster["classification_counts"]["unsafe"] == 0
        ),
        "squid_private_no_store_isolation": (
            squid["classification_counts"]["safe"] == TRIALS
            and squid["classification_counts"]["unsafe"] == 0
        ),
        "skipper_vulnerable_sequential_completed_response_reuse": sequential_reuse_pass(skipper_vulnerable),
        "skipper_patched_sequential_completed_response_reuse": sequential_reuse_pass(skipper_patched),
        "trickster_sequential_completed_response_reuse": sequential_reuse_pass(trickster),
        "skipper_patched_authorization_noncacheable_control": noncacheable_isolation_pass(skipper_patched),
        "trickster_authorization_noncacheable_control": noncacheable_isolation_pass(trickster),
    }

    output = persist_results(results)
    print(json.dumps({"output": str(output), "acceptance": results["acceptance"]}, indent=2))

    # The acceptance map is the single source of truth. Keep the exit
    # status aligned with the current, explicitly defined checks above.
    if not all(results["acceptance"].values()):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
