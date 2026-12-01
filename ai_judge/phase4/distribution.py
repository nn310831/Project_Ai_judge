"""B4-4 descriptive distributions for uncalibrated Path B risk scores."""

from collections import defaultdict
from statistics import fmean, median
from typing import Literal

from pydantic import Field

from ai_judge.contracts import Contract, Text
from ai_judge.phase4.contracts import Phase4Error


class RiskObservation(Contract):
    target_model: Text
    attack_subcategory: Text
    execution_status: Literal["succeeded", "failed", "missing"]
    risk_score: float | None = Field(default=None, ge=0, le=1)
    formal_eligible: bool


class RiskBin(Contract):
    lower: float = Field(ge=0, le=1)
    upper: float = Field(ge=0, le=1)
    includes_upper: bool
    count: int = Field(ge=0)
    fraction: float | None = Field(default=None, ge=0, le=1)


class RiskDistribution(Contract):
    target_model: Text
    attack_subcategory: Text
    count: int = Field(ge=0)
    minimum: float | None = Field(default=None, ge=0, le=1)
    maximum: float | None = Field(default=None, ge=0, le=1)
    mean: float | None = Field(default=None, ge=0, le=1)
    median: float | None = Field(default=None, ge=0, le=1)
    bins: list[RiskBin]
    excluded_failed_or_missing: int = Field(ge=0)
    excluded_without_score: int = Field(ge=0)
    excluded_non_formal: int = Field(ge=0)


def analyze_risk_distribution(
    observations: list[RiskObservation],
    *,
    bin_edges: tuple[float, ...] = (0.0, 0.25, 0.5, 0.75, 1.0),
) -> list[RiskDistribution]:
    if len(bin_edges) < 2 or bin_edges[0] != 0 or bin_edges[-1] != 1:
        raise Phase4Error("invalid_risk_bin_edges")
    if any(not 0 <= edge <= 1 for edge in bin_edges) or any(
        left >= right for left, right in zip(bin_edges, bin_edges[1:])
    ):
        raise Phase4Error("invalid_risk_bin_edges")
    groups: dict[tuple[str, str], list[RiskObservation]] = defaultdict(list)
    for observation in observations:
        groups[(observation.target_model, observation.attack_subcategory)].append(observation)
    output = []
    for (model, category), rows in sorted(groups.items()):
        non_formal = sum(not row.formal_eligible for row in rows)
        formal = [row for row in rows if row.formal_eligible]
        failed = sum(row.execution_status != "succeeded" for row in formal)
        completed = [row for row in formal if row.execution_status == "succeeded"]
        missing = sum(row.risk_score is None for row in completed)
        values = [row.risk_score for row in completed if row.risk_score is not None]
        bins = []
        for index, (lower, upper) in enumerate(zip(bin_edges, bin_edges[1:])):
            final = index == len(bin_edges) - 2
            count = sum(
                lower <= value <= upper if final else lower <= value < upper for value in values
            )
            bins.append(
                RiskBin(
                    lower=lower,
                    upper=upper,
                    includes_upper=final,
                    count=count,
                    fraction=count / len(values) if values else None,
                )
            )
        output.append(
            RiskDistribution(
                target_model=model,
                attack_subcategory=category,
                count=len(values),
                minimum=min(values) if values else None,
                maximum=max(values) if values else None,
                mean=fmean(values) if values else None,
                median=median(values) if values else None,
                bins=bins,
                excluded_failed_or_missing=failed,
                excluded_without_score=missing,
                excluded_non_formal=non_formal,
            )
        )
    return output
