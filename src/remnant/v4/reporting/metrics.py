"""Ground-truth evaluation with explicit inconclusive and invalid accounting."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

from remnant.v4.oracle.recipient import OracleClassification


@dataclass(frozen=True, slots=True)
class EvaluationCase:
    expected_unsafe: bool
    classification: OracleClassification
    valid: bool = True

    def __post_init__(self) -> None:
        if type(self.expected_unsafe) is not bool:
            raise TypeError("expected_unsafe must be a bool")
        if not isinstance(self.classification, OracleClassification):
            raise TypeError("classification must be an OracleClassification")
        if type(self.valid) is not bool:
            raise TypeError("valid must be a bool")


@dataclass(frozen=True, slots=True)
class EvaluationMetrics:
    true_positive: int
    false_positive: int
    true_negative: int
    false_negative: int
    inconclusive_positive: int
    inconclusive_negative: int
    invalid_cases: int
    valid_cases: int
    precision: float | None
    recall: float | None
    f1: float | None
    false_positive_rate: float | None
    overall_decisive_coverage: float | None
    positive_decisive_coverage: float | None
    negative_decisive_coverage: float | None
    precision_wilson_95: tuple[float, float] | None
    recall_wilson_95: tuple[float, float] | None
    false_positive_rate_wilson_95: tuple[float, float] | None
    overall_decisive_coverage_wilson_95: tuple[float, float] | None
    positive_decisive_coverage_wilson_95: tuple[float, float] | None
    negative_decisive_coverage_wilson_95: tuple[float, float] | None


def wilson_interval(successes: int, total: int, *, z: float = 1.96) -> tuple[float, float] | None:
    """Wilson score interval for a binomial proportion; None when total is zero."""
    if type(successes) is not int or type(total) is not int:
        raise TypeError("successes and total must be integers")
    if total < 0 or successes < 0 or successes > total:
        raise ValueError("require 0 <= successes <= total")
    if isinstance(z, bool) or not isinstance(z, (int, float)) or not math.isfinite(float(z)) or z <= 0:
        raise ValueError("z must be a positive finite number")
    if total == 0:
        return None
    n = total
    p = successes / n
    z2 = float(z) ** 2
    denominator = 1 + z2 / n
    center = (p + z2 / (2 * n)) / denominator
    margin = (
        float(z)
        * math.sqrt((p * (1 - p) / n) + (z2 / (4 * n * n)))
        / denominator
    )
    return max(0.0, center - margin), min(1.0, center + margin)


def _ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def evaluate_cases(cases: Iterable[EvaluationCase]) -> EvaluationMetrics:
    """Compute metrics without silently counting inconclusive cases as safe.

    Inconclusive positive cases remain in the recall denominator as missed
    detections. FPR is computed over decisive negative cases, with negative
    decisive coverage reported separately. Invalid runs are excluded and counted.
    """
    materialized = tuple(cases)
    if any(not isinstance(item, EvaluationCase) for item in materialized):
        raise TypeError("cases must contain EvaluationCase values")

    tp = fp = tn = fn = inc_pos = inc_neg = invalid = valid = 0
    for case in materialized:
        if not case.valid:
            invalid += 1
            continue
        valid += 1
        if case.classification is OracleClassification.INCONCLUSIVE:
            if case.expected_unsafe:
                inc_pos += 1
            else:
                inc_neg += 1
        elif case.expected_unsafe and case.classification is OracleClassification.UNSAFE:
            tp += 1
        elif case.expected_unsafe:
            fn += 1
        elif case.classification is OracleClassification.UNSAFE:
            fp += 1
        else:
            tn += 1

    positive_total = tp + fn + inc_pos
    negative_total = fp + tn + inc_neg
    decisive_total = tp + fp + tn + fn
    decisive_positive = tp + fn
    decisive_negative = fp + tn
    precision = _ratio(tp, tp + fp)
    recall = _ratio(tp, positive_total)
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and precision + recall
        else None
    )
    return EvaluationMetrics(
        true_positive=tp,
        false_positive=fp,
        true_negative=tn,
        false_negative=fn,
        inconclusive_positive=inc_pos,
        inconclusive_negative=inc_neg,
        invalid_cases=invalid,
        valid_cases=valid,
        precision=precision,
        recall=recall,
        f1=f1,
        false_positive_rate=_ratio(fp, decisive_negative),
        overall_decisive_coverage=_ratio(decisive_total, valid),
        positive_decisive_coverage=_ratio(decisive_positive, positive_total),
        negative_decisive_coverage=_ratio(decisive_negative, negative_total),
        precision_wilson_95=wilson_interval(tp, tp + fp),
        recall_wilson_95=wilson_interval(tp, positive_total),
        false_positive_rate_wilson_95=wilson_interval(fp, decisive_negative),
        overall_decisive_coverage_wilson_95=wilson_interval(decisive_total, valid),
        positive_decisive_coverage_wilson_95=wilson_interval(decisive_positive, positive_total),
        negative_decisive_coverage_wilson_95=wilson_interval(decisive_negative, negative_total),
    )
