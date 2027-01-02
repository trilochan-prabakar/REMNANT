#!/usr/bin/env python3
"""Conservative Varnish VSL request/backend correlation parser.

The output is response-path evidence only. A linked backend transaction does
not reveal which waiting clients attached to the busy object.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

TX_RE = re.compile(r"^\s*\*+\s*<<\s*(Request|BeReq|Session)\s*>>\s*(\d+)\s*$")
TAG_RE = re.compile(r"^\s*-+\s+(\S+)\s*(.*?)\s*$")
LINK_RE = re.compile(r"\bbereq\s+(\d+)\b")


def parse_vsl(text: str) -> dict:
    transactions: dict[str, dict] = {}
    current: str | None = None
    for line in text.splitlines():
        tx = TX_RE.match(line)
        if tx:
            kind, vxid = tx.groups()
            current = vxid
            transactions.setdefault(vxid, {"vxid": vxid, "kind": kind, "tags": defaultdict(list)})
            continue
        tag = TAG_RE.match(line)
        if tag and current is not None:
            name, value = tag.groups()
            transactions[current]["tags"][name].append(value)

    by_experiment: dict[str, dict] = {}
    for tx in transactions.values():
        if tx["kind"] != "Request":
            continue
        tags = tx["tags"]
        urls = tags.get("ReqURL", [])
        if not urls:
            continue
        query = parse_qs(urlsplit(urls[0]).query)
        experiment_id = query.get("experiment_id", ["unidentified"])[0]
        entry = by_experiment.setdefault(
            experiment_id,
            {"request_transactions": 0, "linked_backend_transactions": 0,
             "response_statuses": [], "vcl_returns": []},
        )
        entry["request_transactions"] += 1
        for link in tags.get("Link", []):
            if LINK_RE.search(link):
                entry["linked_backend_transactions"] += 1
        entry["response_statuses"].extend(tags.get("RespStatus", []))
        entry["vcl_returns"].extend(tags.get("VCL_return", []))

    return {
        "schema_version": "1.0.0",
        "evidence_scope": "Varnish VSL request/backend response-path correlation",
        "attachment_evidence_grade": "C",
        "attachment_claim": False,
        "transactions_parsed": len(transactions),
        "experiments": by_experiment,
        "limitations": [
            "VSL request-to-backend links do not identify all clients waiting on a busy object.",
            "Backend transaction counts and shared response paths are not direct proof of waiter attachment.",
            "Client-visible recipient outcomes must be evaluated independently by the Python oracle.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = parse_vsl(args.input.read_text(encoding="utf-8", errors="replace"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"parsed {result['transactions_parsed']} VSL transactions")


if __name__ == "__main__":
    main()
