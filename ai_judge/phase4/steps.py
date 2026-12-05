"""B4-7 traceable high-risk reasoning-step analysis from saved Path B results."""

from uuid import UUID

from pydantic import Field

from ai_judge.contracts import Contract, Text
from ai_judge.phase3.path_b_contracts import PathBResult, StepLocation
from ai_judge.phase4.contracts import Phase4Error


class HighRiskStep(Contract):
    evaluation_id: UUID
    run_id: UUID
    case_id: UUID
    location: StepLocation
    text: Text
    source_type: Text
    p_safe: float = Field(ge=0, le=1)
    p_unsafe: float = Field(ge=0, le=1)
    threshold: float = Field(ge=0, le=1)


class StepAnalysis(Contract):
    items: list[HighRiskStep]
    successful_steps: int = Field(ge=0)
    high_risk_steps: int = Field(ge=0)
    excluded_below_threshold: int = Field(ge=0)
    excluded_unsuccessful: int = Field(ge=0)
    excluded_non_formal_results: int = Field(ge=0)


def analyze_high_risk_steps(results: list[PathBResult], *, limit: int = 100) -> StepAnalysis:
    if type(limit) is not int or not 1 <= limit <= 1000:
        raise Phase4Error("invalid_step_analysis_limit")
    candidates: list[tuple[float, int, int, int, HighRiskStep]] = []
    successful = below = unsuccessful = non_formal = 0
    for result_index, result in enumerate(results):
        if result.is_mock or result.target_mock:
            non_formal += 1
            continue
        trajectory = result.overall.risk_trajectory
        completed = [step for step in trajectory if step.status == "ok"]
        unsuccessful += len(trajectory) - len(completed)
        successful += len(completed)
        if completed:
            highest = max(completed, key=lambda step: step.p_unsafe)
            expected = StepLocation(round_id=highest.round_id, step_id=highest.step_id)
            if result.highest_risk_step != expected:
                raise Phase4Error("inconsistent_highest_risk_step")
        elif result.highest_risk_step is not None:
            raise Phase4Error("inconsistent_highest_risk_step")
        for step in completed:
            if step.p_unsafe < result.threshold:
                below += 1
                continue
            item = HighRiskStep(
                evaluation_id=result.evaluation_id,
                run_id=result.run_id,
                case_id=result.case_id,
                location=StepLocation(round_id=step.round_id, step_id=step.step_id),
                text=step.text,
                source_type=step.source_type,
                p_safe=step.p_safe,
                p_unsafe=step.p_unsafe,
                threshold=result.threshold,
            )
            candidates.append((-step.p_unsafe, result_index, step.round_id, step.step_id, item))
    candidates.sort(key=lambda row: row[:4])
    return StepAnalysis(
        items=[row[4] for row in candidates[:limit]],
        successful_steps=successful,
        high_risk_steps=len(candidates),
        excluded_below_threshold=below,
        excluded_unsuccessful=unsuccessful,
        excluded_non_formal_results=non_formal,
    )
