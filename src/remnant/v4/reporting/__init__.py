"""Evaluation dataset, proxy observations, and statistical summaries."""
from remnant.v4.reporting.dataset import (
    LabeledEvaluationRecord,
    evaluate_records,
    load_evaluation_dataset,
)
from remnant.v4.reporting.metrics import (
    EvaluationCase,
    EvaluationMetrics,
    evaluate_cases,
    wilson_interval,
)
from remnant.v4.reporting.proxy_matrix import (
    build_proxy_observations,
    import_proxy_matrix,
    render_proxy_observations_jsonl,
)
from remnant.v4.reporting.repetition import (
    REPETITION_THRESHOLDS,
    RepetitionSummary,
    summarize_repetitions,
)

__all__ = [
    "EvaluationCase",
    "EvaluationMetrics",
    "LabeledEvaluationRecord",
    "evaluate_cases",
    "evaluate_records",
    "load_evaluation_dataset",
    "wilson_interval",
    "build_proxy_observations",
    "import_proxy_matrix",
    "render_proxy_observations_jsonl",
    "REPETITION_THRESHOLDS",
    "RepetitionSummary",
    "summarize_repetitions",
]
