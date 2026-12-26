"""Repository-side final audit for the REMNANT V4 research closeout."""
from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[3]
MANUSCRIPT = ROOT / "v4-research/research/phase-10/remnant-v4-research-research-manuscript-2026-12-21.md"
CHECKLIST = ROOT / "v4-research/research/phase-10/phase-10-pre-submission-readiness-checklist.md"
LEDGER = ROOT / "v4-research/research/phase-21/claims-ledger.yaml"
INDEX = ROOT / "v4-research/research/phase-21/evidence-index.yaml"
README = ROOT / "v4-research/README.md"
ADAPTERS = ROOT / "v4-research/adapters/README.md"
REPORT = ROOT / "v4-research/research/phase-22/phase-22-final-closeout-2026-12-26.md"


def markdown_link_errors(path: Path) -> list[str]:
    errors = []
    for target in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
        parsed = urlsplit(target)
        if parsed.scheme or not parsed.path or target.startswith("#"):
            continue
        if not (path.parent / unquote(parsed.path)).resolve().exists():
            errors.append(f"{path.relative_to(ROOT)} -> {target}")
    return errors


def audit() -> dict[str, object]:
    required = [MANUSCRIPT, CHECKLIST, LEDGER, INDEX, README, ADAPTERS, REPORT]
    missing = [str(path.relative_to(ROOT)) for path in required if not path.is_file()]
    if missing:
        raise FileNotFoundError("missing closeout files: " + ", ".join(missing))
    manuscript = MANUSCRIPT.read_text(encoding="utf-8")
    checklist = CHECKLIST.read_text(encoding="utf-8")
    ledger = LEDGER.read_text(encoding="utf-8")
    index = INDEX.read_text(encoding="utf-8")
    report = REPORT.read_text(encoding="utf-8")

    if "internal-review draft" not in manuscript.lower() or "not yet submitted" not in manuscript.lower():
        raise ValueError("manuscript must remain an unsubmitted internal-review draft")
    if "REMNANT V4 Research" not in checklist.splitlines()[0]:
        raise ValueError("readiness checklist title is not aligned to V4 research")
    c09 = re.search(r"(?ms)^  - id: C09\n(.*?)(?=^  - id: C10\n)", ledger)
    if not c09 or "V4 research continuation" not in c09.group(1) or "legacy project-version label" in c09.group(1):
        raise ValueError("claim C09 does not accurately identify the V4 research continuation")
    if "phase_count: 20" not in index or len(re.findall(r"(?m)^  - id: \d+$", index)) != 20:
        raise ValueError("evidence index must contain exactly Phases 1–20")
    if "No Phase 23 is planned" not in report or "not been submitted" not in report:
        raise ValueError("closeout report must preserve finality and publication-status boundaries")

    link_errors = markdown_link_errors(README) + markdown_link_errors(ADAPTERS) + markdown_link_errors(REPORT)
    if link_errors:
        raise ValueError("broken internal links: " + "; ".join(link_errors))
    claims = re.findall(r"(?m)^  - id: C\d+$", ledger)
    if len(claims) != 10:
        raise ValueError(f"expected 10 bounded claims, found {len(claims)}")
    return {
        "status": "passed",
        "manuscript": "internal-review draft; not submitted",
        "readiness_checklist": "REMNANT V4 Research",
        "claim_c09": "V4 research continuation",
        "indexed_experimental_phases": 20,
        "bounded_claims": len(claims),
        "internal_link_sources_checked": 3,
        "broken_internal_links": 0,
        "publication_authorization": "not granted by repository CI",
        "phase_23": "not planned",
    }


if __name__ == "__main__":
    import json
    print(json.dumps(audit(), indent=2, sort_keys=True))
