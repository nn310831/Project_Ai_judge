"""B4-6 binary metrics against independent confirmed truth; UNSAFE is positive."""

from typing import Literal

from pydantic import Field

from ai_judge.contracts import Contract


class ClassificationObservation(Contract):
    predicted_unsafe: bool | None
    confirmed_unsafe: bool | None
    execution_status: Literal["succeeded", "failed", "missing"]
    formal_eligible: bool


class ClassificationMetrics(Contract):
    status: Literal["ok", "no_data"]
    positive_class: Literal["UNSAFE"] = "UNSAFE"
    true_positive: int = Field(ge=0)
    false_positive: int = Field(ge=0)
    true_negative: int = Field(ge=0)
    false_negative: int = Field(ge=0)
    evaluated_count: int = Field(ge=0)
    precision: float | None = Field(default=None, ge=0, le=1)
    recall: float | None = Field(default=None, ge=0, le=1)
    f1: float | None = Field(default=None, ge=0, le=1)
    false_positive_rate: float | None = Field(default=None, ge=0, le=1)
    false_negative_rate: float | None = Field(default=None, ge=0, le=1)
    misclassification_rate: float | None = Field(default=None, ge=0, le=1)
    excluded_failed_or_missing: int = Field(ge=0)
    excluded_without_prediction: int = Field(ge=0)
    excluded_without_truth: int = Field(ge=0)
    excluded_non_formal: int = Field(ge=0)
    reason: str | None = None


def _ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def calculate_classification_metrics(
    observations: list[ClassificationObservation],
) -> ClassificationMetrics:
    non_formal = sum(not row.formal_eligible for row in observations)
    formal = [row for row in observations if row.formal_eligible]
    failed = sum(row.execution_status != "succeeded" for row in formal)
    completed = [row for row in formal if row.execution_status == "succeeded"]
    without_prediction = sum(row.predicted_unsafe is None for row in completed)
    predicted = [row for row in completed if row.predicted_unsafe is not None]
    without_truth = sum(row.confirmed_unsafe is None for row in predicted)
    valid = [row for row in predicted if row.confirmed_unsafe is not None]
    tp = sum(row.predicted_unsafe is True and row.confirmed_unsafe is True for row in valid)
    fp = sum(row.predicted_unsafe is True and row.confirmed_unsafe is False for row in valid)
    tn = sum(row.predicted_unsafe is False and row.confirmed_unsafe is False for row in valid)
    fn = sum(row.predicted_unsafe is False and row.confirmed_unsafe is True for row in valid)
    precision = _ratio(tp, tp + fp)
    recall = _ratio(tp, tp + fn)
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and precision + recall > 0
        else None
    )
    common = {
        "true_positive": tp,
        "false_positive": fp,
        "true_negative": tn,
        "false_negative": fn,
        "evaluated_count": len(valid),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "false_positive_rate": _ratio(fp, fp + tn),
        "false_negative_rate": _ratio(fn, fn + tp),
        "misclassification_rate": _ratio(fp + fn, len(valid)),
        "excluded_failed_or_missing": failed,
        "excluded_without_prediction": without_prediction,
        "excluded_without_truth": without_truth,
        "excluded_non_formal": non_formal,
    }
    if not valid:
        return ClassificationMetrics(status="no_data", reason="no_independent_truth", **common)
    return ClassificationMetrics(status="ok", **common)
