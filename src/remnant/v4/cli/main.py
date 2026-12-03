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
from remnant.v4.authentication.state import AuthStateController, CredentialState
from remnant.v4.core.config import V4ConfigLoader
from remnant.v4.core.events import EventJournal
from remnant.v4.evidence.sqlite import V4EvidenceStore
from remnant.v4.origin.lab import OriginLab
from remnant.v4.oracle.recipient import evaluate_recipient
from remnant.v4.scheduler.barriers import AsyncBarrier
from remnant.v4.scheduler.cohort import CohortBarrier


async def _execute_demo(mode: str) -> tuple[EventJournal, object, dict[str, object]]:
    if mode not in {"unsafe", "safe"}:
        raise ValueError("mode must be unsafe or safe")

    journal = EventJournal()
    auth = AuthStateController(journal)
    auth.register("alice")
    auth.register("bob")

    resource_id = "cli-demo-report"
    lab = OriginLab(journal=journal, auth_controller=auth)
    lab.grant("alice", resource_id)
    lab.grant("bob", resource_id)

    origin_transport = httpx.ASGITransport(app=lab.create_app())
    async with httpx.AsyncClient(
        transport=origin_transport, base_url="http://origin.test"
    ) as origin:
        key_mode = (
            CoalescingKeyMode.RESOURCE_ONLY
            if mode == "unsafe"
            else CoalescingKeyMode.PRINCIPAL_RESOURCE
        )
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
                alice_task = asyncio.create_task(
                    proxy.get(
                        f"/resource/{resource_id}",
                        headers={"X-REMNANT-PRINCIPAL": "alice"},
                    )
                )
                await gate.wait_until_reached(timeout=5)
                bob_task = asyncio.create_task(
                    proxy.get(
                        f"/resource/{resource_id}",
                        headers={"X-REMNANT-PRINCIPAL": "bob"},
                    )
                )
                await coalescer.wait_for_followers(resource_id, "alice", timeout=5)
                auth.set_credential_state("bob", CredentialState.REVOKED)
                gate.release()
                alice_response, bob_response = await asyncio.gather(alice_task, bob_task)
            else:
                gate = CohortBarrier(
                    "cli-hold-both-principals",
                    ["alice", "bob"],
                    journal=journal,
                )
                lab.attach_barrier(resource_id, gate)
                alice_task = asyncio.create_task(
                    proxy.get(
                        f"/resource/{resource_id}",
                        headers={"X-REMNANT-PRINCIPAL": "alice"},
                    )
                )
                bob_task = asyncio.create_task(
                    proxy.get(
                        f"/resource/{resource_id}",
                        headers={"X-REMNANT-PRINCIPAL": "bob"},
                    )
                )
                await gate.wait_for_all(timeout=5)
                auth.set_credential_state("bob", CredentialState.REVOKED)
                gate.release()
                alice_response, bob_response = await asyncio.gather(alice_task, bob_task)

    decision = evaluate_recipient(
        principal_label="bob",
        expected_authorized=False,
        response_status=bob_response.status_code,
        response_body=bob_response.content,
        known_canaries={
            "alice": lab.canary_for("alice", resource_id),
            "bob": lab.canary_for("bob", resource_id),
        },
    )
    result = {
        "mode": mode,
        "alice_status": alice_response.status_code,
        "bob_status": bob_response.status_code,
        "bob_returned_principal": bob_response.json().get("principal"),
        "bob_classification": decision.classification.value,
        "event_count": len(journal),
    }
    return journal, decision, result


def _demo(args: argparse.Namespace) -> int:
    journal, decision, result = asyncio.run(_execute_demo(args.mode))
    run_id = uuid4().hex
    configuration = json.dumps(
        {"mode": args.mode, "resource_id": "cli-demo-report"},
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
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0 if exported["integrity_valid"] else 1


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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="remnant-v4",
        description="PRISM-Cache controlled request-coalescing experiments",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate-config", help="validate and fingerprint a YAML experiment")
    validate.add_argument("--path", required=True)
    validate.set_defaults(handler=_validate_config)

    demo = subparsers.add_parser("demo", help="run the synthetic safe/unsafe comparison")
    demo.add_argument("--mode", choices=("unsafe", "safe"), default="unsafe")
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
