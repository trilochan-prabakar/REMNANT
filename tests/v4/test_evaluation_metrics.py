"""Tests for publication-facing evaluation metrics."""
import pytest

from remnant.v4.oracle.recipient import OracleClassification as C
from remnant.v4.reporting.metrics import EvaluationCase, evaluate_cases, wilson_interval


def test_metrics_compute_confusion_matrix_and_coverage():
    result = evaluate_cases(
        [
            EvaluationCase(True, C.UNSAFE),
            EvaluationCase(True, C.UNSAFE),
            EvaluationCase(True, C.SAFE),
            EvaluationCase(False, C.UNSAFE),
            EvaluationCase(False, C.SAFE),
            EvaluationCase(False, C.INCONCLUSIVE),
            EvaluationCase(True, C.INCONCLUSIVE),
            EvaluationCase(True, C.UNSAFE, valid=False),
        ]
    )
    assert (result.true_positive, result.false_positive) == (2, 1)
    assert (result.true_negative, result.false_negative) == (1, 1)
    assert (result.inconclusive_positive, result.inconclusive_negative) == (1, 1)
    assert result.invalid_cases == 1
    assert result.valid_cases == 7
    assert result.precision == pytest.approx(2 / 3)
    assert result.recall == pytest.approx(2 / 4)
    assert result.false_positive_rate == pytest.approx(1 / 2)
    assert result.overall_decisive_coverage == pytest.approx(5 / 7)
    assert result.positive_decisive_coverage == pytest.approx(3 / 4)
    assert result.negative_decisive_coverage == pytest.approx(2 / 3)
    assert result.recall_wilson_95 is not None
    assert result.false_positive_rate_wilson_95 is not None


def test_perfect_classification_has_expected_metrics():
    result = evaluate_cases(
        [
            EvaluationCase(True, C.UNSAFE),
            EvaluationCase(True, C.UNSAFE),
            EvaluationCase(False, C.SAFE),
            EvaluationCase(False, C.SAFE),
        ]
    )
    assert result.precision == 1.0
    assert result.recall == 1.0
    assert result.f1 == 1.0
    assert result.false_positive_rate == 0.0
    assert result.overall_decisive_coverage == 1.0


def test_empty_and_all_inconclusive_cases_are_not_misreported_as_perfect():
    empty = evaluate_cases([])
    assert empty.valid_cases == 0
    assert empty.precision is None
    assert empty.recall is None
    assert empty.overall_decisive_coverage is None

    result = evaluate_cases(
        [EvaluationCase(True, C.INCONCLUSIVE), EvaluationCase(False, C.INCONCLUSIVE)]
    )
    assert result.recall == 0.0
    assert result.precision is None
    assert result.overall_decisive_coverage == 0.0


def test_wilson_interval_handles_boundaries_and_invalid_inputs():
    assert wilson_interval(0, 0) is None
    lower, upper = wilson_interval(10, 10)
    assert 0 < lower < 1
    assert lower < upper == 1
    with pytest.raises(ValueError):
        wilson_interval(2, 1)
    with pytest.raises(ValueError):
        wilson_interval(1, 2, z=0)
