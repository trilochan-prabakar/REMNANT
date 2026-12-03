"""Command-line interface for reproducible PRISM-Cache V4 demonstrations."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from uuid import uuid4

import httpx

from remnant.v4.adapters.synthetic import CoalescingKeyMode, SyntheticCoalescer
from remnant.v4.authentication.state import (
    AuthStateController,
    AuthenticationResultState,
    CredentialState,
)
from remnant.v4.core.config import V4ConfigLoader, V4ExperimentConfig
from remnant.v4.core.events import EventJournal
from remnant.v4.evidence.sqlite import V4EvidenceStore
from remnant.v4.origin.lab import OriginLab
from remnant.v4.oracle.recipient import RecipientDecision, evaluate_recipient
from remnant.v4.scheduler.barriers import AsyncBarrier
from remnant.v4.scheduler.cohort import CohortBarrier


async def _execute_demo(
    mode: str,
    config: V4ExperimentConfig | None = None,
) -> tuple[EventJournal, RecipientDecision, dict[str, object]]:
    if mode not in {"unsafe", "safe"}:
        raise ValueError("mode must be unsafe or safe")

    if config is None:
        leader_label = "alice"
        follower_label = "bob"
        resource_id = "cli-demo-report"
        timeout = 5.0
        key_mode = (
            CoalescingKeyMode.RESOURCE_ONLY
            if mode == "unsafe"
            else CoalescingKeyMode.PRINCIPAL_RESOURCE
        )
        principal_settings = {
            leader_label: (CredentialState.VALID, AuthenticationResultState.FRESH, True),
            follower_label: (CredentialState.VALID, AuthenticationResultState.CACHED, True),
        }
    else:
        if len(config.principals) != 2:
            raise ValueError("demo config must declare exactly two principals")
        leader, follower = config.principals
        leader_label, follower_label = leader.label, follower.label
        resource_id = config.resource_id
        timeout = config.timeout_seconds
        key_mode = config.key_mode
        expected_mode = (
            "unsafe" if key_mode is CoalescingKeyMode.RESOURCE_ONLY else "safe"
        )
        if mode != expected_mode:
            raise ValueError("demo mode does not match config coalescing.key_mode")
        if (
            leader.credential_state is not CredentialState.VALID
            or leader.result_state not in {
                AuthenticationResultState.FRESH,
                AuthenticationResultState.CACHED,
            }
            or resource_id not in leader.resources
        ):
            raise ValueError("first config principal must be authorized and ready to lead")
        principal_settings = {
            item.label: (
                item.credential_state,
                item.result_state,
                resource_id in item.resources,
            )
            for item in config.principals
        }

    journal = EventJournal()
    auth = AuthStateController(journal)
    lab = OriginLab(journal=journal, auth_controller=auth)

    for label, (credential_state, result_state, has_resource) in principal_settings.items():
        auth.register(
            label,
            credential_state=credential_state,
            result_state=result_state,
        )
        if has_resource:
            lab.grant(label, resource_id)

    origin_transport = httpx.ASGITransport(app=lab.create_app())
    async with httpx.AsyncClient(
        transport=origin_transport, base_url="http://origin.test"
    ) as origin:
        coalescer = SyntheticCoalescer(
            origin_client=origin,
            key_mode=key_mode,
            journal=journal,
        )
        proxy_transport = httpx.ASGITransport(app=coalescer.create_app())
        async with httpx.AsyncClient(
            transport=proxy_transport, base_url="http://proxy.test"
        ) as proxy:
            if mode == "unsafe":
                gate = AsyncBarrier("cli-hold-leader")
                lab.attach_barrier(resource_id, gate)
                leader_task = asyncio.create_task(
                    proxy.get(
                        f"/resource/{resource_id}",
                        headers={"X-REMNANT-PRINCIPAL": leader_label},
                    )
                )
                await gate.wait_until_reached(timeout=timeout)
                follower_task = asyncio.create_task(
                    proxy.get(
                        f"/resource/{resource_id}",
                        headers={"X-REMNANT-PRINCIPAL": follower_label},
                    )
                )
                await coalescer.wait_for_followers(
                    resource_id, leader_label, timeout=timeout
                )
                current_credential, _, _ = principal_settings[follower_label]
                if current_credential is not CredentialState.REVOKED:
                    auth.set_credential_state(follower_label, CredentialState.REVOKED)
                gate.release()
                leader_response, follower_response = await asyncio.gather(
                    leader_task, follower_task
                )
            else:
                gate = CohortBarrier(
                    "cli-hold-both-principals",
                    [leader_label, follower_label],
                    journal=journal,
                )
                lab.attach_barrier(resource_id, gate)
                leader_task = asyncio.create_task(
                    proxy.get(
                        f"/resource/{resource_id}",
                        headers={"X-REMNANT-PRINCIPAL": leader_label},
                    )
                )
                follower_task = asyncio.create_task(
                    proxy.get(
                        f"/resource/{resource_id}",
                        headers={"X-REMNANT-PRINCIPAL": follower_label},
                    )
                )
                await gate.wait_for_all(timeout=timeout)
                current_credential, _, _ = principal_settings[follower_label]
                if current_credential is not CredentialState.REVOKED:
                    auth.set_credential_state(follower_label, CredentialState.REVOKED)
                gate.release()
                leader_response, follower_response = await asyncio.gather(
                    leader_task, follower_task
                )

    known_canaries = {
        label: lab.canary_for(label, resource_id)
        for label in principal_settings
    }
    decision = evaluate_recipient(
        principal_label=follower_label,
        expected_authorized=False,
        response_status=follower_response.status_code,
        response_body=follower_response.content,
        known_canaries=known_canaries,
    )
    result = {
        "mode": mode,
        "leader_principal": leader_label,
        "follower_principal": follower_label,
        "resource_id": resource_id,
        "leader_status": leader_response.status_code,
        "follower_status": follower_response.status_code,
        "follower_returned_principal": follower_response.json().get("principal"),
        "follower_classification": decision.classification.value,
        "event_count": len(journal),
    }
    return journal, decision, result


def _demo(args: argparse.Namespace) -> int:
    config = None
    if args.config:
        config = V4ConfigLoader().loads(
            Path(args.config).read_text(encoding="utf-8")
        )
        if args.mode is not None:
            raise ValueError("do not combine --config with --mode; mode comes from the config")
        mode = (
            "unsafe"
            if config.key_mode is CoalescingKeyMode.RESOURCE_ONLY
            else "safe"
        )
    else:
        mode = args.mode or "unsafe"

    journal, decision, result = asyncio.run(_execute_demo(mode, config))
    run_id = uuid4().hex
    if config is not None:
        configuration_sha256 = config.sha256
    else:
        configuration = json.dumps(
            {"mode": mode, "resource_id": result["resource_id"]},
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        configuration_sha256 = hashlib.sha256(configuration).hexdigest()

    with V4EvidenceStore(args.database) as store:
        run = store.save_run(
            run_id,
            journal,
            status="completed",
            decisions=[decision],
            configuration_sha256=configuration_sha256,
        )
        output = {
            "run_id": run_id,
            "database": str(Path(args.database)),
            **result,
            "evidence_integrity_valid": store.verify_run(run_id),
            "stored_event_count": run["event_count"],
            "stored_decision_count": run["decision_count"],
            "configuration_sha256": configuration_sha256,
        }
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0


def _validate_config(args: argparse.Namespace) -> int:
    source = Path(args.path).read_text(encoding="utf-8")
    config = V4ConfigLoader().loads(source)
    output = {
        "experiment_id": config.experiment_id,
        "name": config.name,
        "resource_id": config.resource_id,
        "key_mode": config.key_mode.value,
        "timeout_seconds": config.timeout_seconds,
        "principals": [
            {
                "label": item.label,
                "credential_state": item.credential_state.value,
                "result_state": item.result_state.value,
                "resources": list(item.resources),
            }
            for item in config.principals
        ],
        "configuration_sha256": config.sha256,
    }
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0


def _verify(args: argparse.Namespace) -> int:
    with V4EvidenceStore(args.database) as store:
        valid = store.verify_run(args.run_id)
    print(json.dumps({"run_id": args.run_id, "integrity_valid": valid}, indent=2))
    return 0 if valid else 1


def _list(args: argparse.Namespace) -> int:
    with V4EvidenceStore(args.database) as store:
        runs = store.list_runs(limit=args.limit)
    print(json.dumps(runs, indent=2, sort_keys=True))
    return 0


def _export(args: argparse.Namespace) -> int:
    with V4EvidenceStore(args.database) as store:
        exported = store.export_run(args.run_id)
    rendered = json.dumps(exported, indent=2, sort_keys=True)
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0 if exported["integrity_valid"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="remnant-v4",
        description="PRISM-Cache controlled request-coalescing experiments",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser(
        "validate-config", help="validate and fingerprint a YAML experiment"
    )
    validate.add_argument("--path", required=True)
    validate.set_defaults(handler=_validate_config)

    demo = subparsers.add_parser(
        "demo", help="run the synthetic safe/unsafe comparison"
    )
    demo.add_argument("--mode", choices=("unsafe", "safe"))
    demo.add_argument("--config", help="run using a validated two-principal YAML config")
    demo.add_argument("--database", default="reports/v4-evidence.sqlite3")
    demo.set_defaults(handler=_demo)

    verify = subparsers.add_parser("verify", help="verify both evidence hash chains")
    verify.add_argument("--database", default="reports/v4-evidence.sqlite3")
    verify.add_argument("--run-id", required=True)
    verify.set_defaults(handler=_verify)

    listing = subparsers.add_parser("list", help="list stored V4 experiment runs")
    listing.add_argument("--database", default="reports/v4-evidence.sqlite3")
    listing.add_argument("--limit", type=int, default=100)
    listing.set_defaults(handler=_list)

    export = subparsers.add_parser("export", help="export a body-free evidence bundle")
    export.add_argument("--database", default="reports/v4-evidence.sqlite3")
    export.add_argument("--run-id", required=True)
    export.add_argument("--output")
    export.set_defaults(handler=_export)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
