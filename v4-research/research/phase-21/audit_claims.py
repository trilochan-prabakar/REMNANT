"""Validate the V4 research final evidence index, claim ledger, Phase 20 totals and README links."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml


def internal_link_errors(root: Path, markdown_paths: list[str]) -> list[dict[str, str]]:
    errors = []
    pattern = re.compile(r"\]\(([^)]+)\)")
    for relative in markdown_paths:
        source = root / relative
        text = source.read_text(encoding="utf-8")
        for target in pattern.findall(text):
            parsed = urlsplit(target)
            if not parsed.path or parsed.scheme or target.startswith("#"):
                continue
            resolved = (source.parent / unquote(parsed.path)).resolve()
            if not resolved.exists():
                errors.append({"source": relative, "target": target, "resolved": str(resolved.relative_to(root.resolve())) if resolved.is_relative_to(root.resolve()) else str(resolved)})
    return errors


def audit(root: Path) -> dict:
    ledger = yaml.safe_load((root / "v4-research/research/phase-21/claims-ledger.yaml").read_text(encoding="utf-8"))
    index = yaml.safe_load((root / "v4-research/research/phase-21/evidence-index.yaml").read_text(encoding="utf-8"))
    summary = json.loads((root / "v4-research/research/phase-20/phase20-results-summary.json").read_text(encoding="utf-8"))
    if ledger.get("schema_version") != "1.0.0" or index.get("schema_version") != "1.0.0":
        raise ValueError("unsupported ledger/index schema")
    phases = index.get("phases", [])
    if [p["id"] for p in phases] != list(range(1, 21)):
        raise ValueError("evidence index must enumerate phases 1 through 20 exactly once")
    missing = []
    for phase in phases:
        if not phase.get("primary_evidence"):
            raise ValueError(f"phase {phase['id']} has no primary evidence")
        for path in phase["primary_evidence"]:
            if not (root / path).is_file():
                missing.append(path)
    claims = ledger.get("claims", [])
    ids = [claim.get("id") for claim in claims]
    if len(ids) != len(set(ids)) or len(claims) < 8:
        raise ValueError("claim IDs must be unique and ledger must retain the core bounded claims")
    for claim in claims:
        for field in ("statement", "scope", "evidence_paths", "allowed_wording", "prohibited_extensions", "attachment_evidence_grade"):
            if not claim.get(field):
                raise ValueError(f"{claim.get('id')}: missing required field {field}")
        for path in claim["evidence_paths"]:
            if not (root / path).is_file():
                missing.append(path)
    totals = summary["totals"]
    if (totals["trials_valid"], totals["recipient_rows_valid"], totals["timeouts"], totals["unauthorized_reuse"]) != (180, 540, 0, 0):
        raise ValueError(f"Phase 20 summary totals do not reconcile: {totals}")
    if len(summary.get("cells", [])) != 6 or any(cell.get("valid_trials") != 30 or cell.get("valid_recipient_rows") != 90 for cell in summary["cells"]):
        raise ValueError("Phase 20 six-cell summary is incomplete")
    if missing:
        raise FileNotFoundError("missing evidence paths: " + ", ".join(sorted(set(missing))))
    links = internal_link_errors(root, ["v4-research/README.md", "v4-research/adapters/README.md"])
    if links:
        raise ValueError("broken internal README links: " + json.dumps(links, sort_keys=True))
    manuscript = (root / "v4-research/research/phase-10/remnant-v4-research-research-manuscript-2026-12-21.md").read_text(encoding="utf-8")
    if "not yet submitted" not in manuscript.lower() and "not submitted" not in manuscript.lower():
        raise ValueError("Phase 10 manuscript submission status is not explicitly internal/unsubmitted")
    root_readme = (root / "README.md").read_text(encoding="utf-8")
    if "V4.0.0" not in root_readme or "V4 Research" not in (root / "v4-research/README.md").read_text(encoding="utf-8"):
        raise ValueError("V4 release/research boundary is not explicit")
    return {
        "schema_version": "1.0.0",
        "phases_indexed": len(phases),
        "claims_audited": len(claims),
        "phase20_trials_valid": totals["trials_valid"],
        "phase20_recipient_rows_valid": totals["recipient_rows_valid"],
        "internal_links_checked": len(["v4-research/README.md", "v4-research/adapters/README.md"]),
        "broken_internal_links": 0,
        "manuscript_status": "internal-review draft; not submitted",
        "version_boundary": "V4.0.0 released baseline; PR #18 is the V4 research continuation",
        "claim_boundary": "No universal proxy guarantee, production security claim, complete-stream claim from AddClient registration, or absolute novelty/priority claim.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.root.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"audited {result['phases_indexed']} phases and {result['claims_audited']} claims; Phase 20 reconciles to {result['phase20_trials_valid']} trials/{result['phase20_recipient_rows_valid']} rows")


if __name__ == "__main__":
    main()
