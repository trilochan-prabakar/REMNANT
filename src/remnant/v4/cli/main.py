"""Command-line interface for reproducible PRISM-Cache V4 demonstrations."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import sqlite3
import sys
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
from remnant.v4.core.runner import SyntheticExperimentRunner
from remnant.v4.evidence.sqlite import V4EvidenceStore
from remnant.v4.origin.lab import OriginLab
from remnant.v4.oracle.recipient import RecipientDecision, evaluate_recipient
from remnant.v4.scheduler.barriers import AsyncBarrier
from remnant.v4.scheduler.cohort import CohortBarrier


async def _execute_demo(
    mode: str,
    config: V4ExperimentConfig | None = None,
) -> tuple[EventJournal, tuple[RecipientDecision, ...], dict[str, object]]:
    if mode not in {"unsafe", "safe"}:
        raise ValueError("mode must be unsafe or safe")
    if config is None:
        key_mode = (
            "resource_only" if mode == "unsafe" else "principal_resource"
        )
        config = V4ConfigLoader().loads(
            f"""
schema_version: 1
experiment:
  id: cli-{mode}-demo
  name: PRISM-Cache {mode} synthetic demonstration
resource:
  id: cli-demo-report
coalescing:
  key_mode: {key_mode}
schedule:
  timeout_seconds: 5
principals:
  - label: alice
    credential_state: valid
    result_state: fresh
    resources: [cli-demo-report]
  - label: bob
    credential_state: valid
    result_state: cached
    resources: [cli-demo-report]
"""
        )
    expected_mode = (
        "unsafe" if config.key_mode is CoalescingKeyMode.RESOURCE_ONLY else "safe"
    )
    if mode != expected_mode:
        raise ValueError("demo mode does not match config coalescing.key_mode")
    if len(config.principals) < 2:
        raise ValueError("demo config must declare at least two principals")

    follower_label = config.principals[1].label
    run = await SyntheticExperimentRunner(config).run(
        credential_transitions={follower_label: CredentialState.REVOKED}
    )
    statuses = dict(run.response_statuses)
    decisions = {item.principal_label: item for item in run.decisions}
    result = {
        "mode": mode,
        "leader_principal": run.leader_principal,
        "follower_principal": follower_label,
        "resource_id": config.resource_id,
        "leader_status": statuses[run.leader_principal],
        "follower_status": statuses[follower_label],
        "follower_returned_principal": decisions[follower_label].returned_principal,
        "follower_classification": decisions[follower_label].classification.value,
        "principal_statuses": list(run.response_statuses),
        "unsafe_decisions": run.unsafe_count,
        "inconclusive_decisions": run.inconclusive_count,
        "event_count": run.event_count,
    }
    return run.journal, run.decisions, result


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

    journal, decisions, result = asyncio.run(_execute_demo(mode, config))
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
            decisions=decisions,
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
        if output_path.is_symlink():
            raise ValueError("export output path must not be a symbolic link")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered + "\n", encoding="utf-8")
        if os.name == "posix":
            os.chmod(output_path, 0o600)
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
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except (OSError, ValueError, KeyError, sqlite3.Error) as exc:
        print(f"{parser.prog}: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
