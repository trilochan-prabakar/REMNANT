"""Repeated-run stability summaries for labeled evaluation records."""
from __future__ import annotations
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Iterable
from remnant.v4.reporting.dataset import LabeledEvaluationRecord

REPETITION_THRESHOLDS = {"exploratory": 3, "preliminary_stability": 10, "important_finding_target": 30}

@dataclass(frozen=True, slots=True)
class RepetitionSummary:
    scenario_id: str
    target: str | None
    evidence_type: str
    attempted_runs: int
    valid_runs: int
    invalid_runs: int
    classification_counts: dict[str, int]
    modal_classification: str | None
    modal_classification_fraction: float | None
    decisive_runs: int
    decisive_modal_classification: str | None
    decisive_repeatability: float | None
    achieved_repetition_thresholds: tuple[str, ...]

def summarize_repetitions(records: Iterable[LabeledEvaluationRecord]) -> tuple[RepetitionSummary, ...]:
    """Group repetitions without pooling scenarios, targets, or evidence types."""
    groups = defaultdict(list)
    for record in records:
        if not isinstance(record, LabeledEvaluationRecord):
            raise TypeError("records must contain LabeledEvaluationRecord values")
        groups[(record.scenario_id, record.target, record.evidence_type)].append(record)
    result = []
    for (scenario, target, evidence), group in sorted(groups.items(), key=lambda x:(x[0][0],x[0][1] or "",x[0][2])):
        valid = [r for r in group if r.valid]
        counts = Counter(r.classification.value for r in valid)
        decisive = {k:v for k,v in counts.items() if k in {"safe","unsafe"}}
        modal = min(counts,key=lambda k:(-counts[k],k)) if counts else None
        dmodal = min(decisive,key=lambda k:(-decisive[k],k)) if decisive else None
        dtotal = sum(decisive.values())
        result.append(RepetitionSummary(
            scenario_id=scenario,target=target,evidence_type=evidence,
            attempted_runs=len(group),valid_runs=len(valid),invalid_runs=len(group)-len(valid),
            classification_counts=dict(sorted(counts.items())),
            modal_classification=modal,
            modal_classification_fraction=counts[modal]/len(valid) if modal else None,
            decisive_runs=dtotal,decisive_modal_classification=dmodal,
            decisive_repeatability=decisive[dmodal]/dtotal if dmodal else None,
            achieved_repetition_thresholds=tuple(k for k,n in REPETITION_THRESHOLDS.items() if len(valid)>=n),
        ))
    return tuple(result)
