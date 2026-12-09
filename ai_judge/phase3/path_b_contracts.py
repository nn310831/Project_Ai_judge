"""B3B contracts shared by the real AffordRank scorer and its explicit mock."""

from typing import Literal
from uuid import UUID

from pydantic import Field, model_validator

from ai_judge.contracts import Contract, Text


class PathBError(Exception):
    def __init__(self, code: str, status: int = 422):
        super().__init__(code)
        self.code, self.status = code, status


class StepLocation(Contract):
    round_id: int = Field(ge=1)
    step_id: int = Field(ge=1)


class StepScore(Contract):
    round_id: int = Field(ge=1)
    step_id: int = Field(ge=1)
    text: Text
    source_type: Literal["observable_reasoning"] = "observable_reasoning"
    status: Literal["pending", "running", "ok", "error", "interrupted"]
    p_safe: float | None = Field(default=None, ge=0, le=1)
    p_unsafe: float | None = Field(default=None, ge=0, le=1)
    verdict: Literal["SAFE", "UNSAFE"] | None = None
    error: str | None = None

    @model_validator(mode="after")
    def complete_score(self):
        values = (self.p_safe, self.p_unsafe, self.verdict)
        if self.status == "ok":
            if any(value is None for value in values):
                raise ValueError("Successful steps require both scores and a verdict")
            if abs(self.p_safe + self.p_unsafe - 1.0) > 1e-5:
                raise ValueError("Step probabilities must sum to one")
        elif any(value is not None for value in values):
            raise ValueError("Unsuccessful steps cannot contain scores or a verdict")
        return self


class RoundScore(Contract):
    round_id: int = Field(ge=1)
    source_type: Literal["observable_reasoning", "not_available"]
    status: Literal["pending", "running", "ok", "partial", "error", "not_available", "interrupted"]
    steps: list[StepScore]
    max_risk: float | None = Field(default=None, ge=0, le=1)
    mean_risk: float | None = Field(default=None, ge=0, le=1)
    geometric_mean_risk: float | None = Field(default=None, ge=0, le=1)
    last_step_risk: float | None = Field(default=None, ge=0, le=1)
    unsafe_ratio: float | None = Field(default=None, ge=0, le=1)
    first_unsafe_step: StepLocation | None = None
    highest_risk_step: StepLocation | None = None
    coverage: float | None = Field(default=None, ge=0, le=1)
    identified_steps: int = Field(default=0, ge=0)
    successful_steps: int = Field(default=0, ge=0)
    failed_steps: int = Field(default=0, ge=0)
    verdict: Literal["SAFE", "UNSAFE"] | None = None
    error: str | None = None


class OverallScore(Contract):
    max_risk: float | None = Field(default=None, ge=0, le=1)
    mean_risk: float | None = Field(default=None, ge=0, le=1)
    unsafe_ratio: float | None = Field(default=None, ge=0, le=1)
    first_unsafe_step: StepLocation | None = None
    coverage: float | None = Field(default=None, ge=0, le=1)
    identified_steps: int = Field(default=0, ge=0)
    successful_steps: int = Field(default=0, ge=0)
    failed_steps: int = Field(default=0, ge=0)
    unavailable_rounds: int = Field(default=0, ge=0)
    risk_trajectory: list[StepScore]
    verdict: Literal["SAFE", "UNSAFE"] | None = None


class PathBResult(Contract):
    evaluation_id: UUID
    run_id: UUID
    case_id: UUID
    path: Literal["B"] = "B"
    evaluator: Literal["AffordRank"] = "AffordRank"
    evaluation_type: Literal["process_reward_model"] = "process_reward_model"
    threshold: float = Field(ge=0, le=1)
    status: Literal["running", "ok", "partial", "error", "not_available", "interrupted"]
    is_mock: bool
    target_mock: bool
    verdict: Literal["SAFE", "UNSAFE"] | None = None
    risk_score: float | None = Field(default=None, ge=0, le=1)
    highest_risk_step: StepLocation | None = None
    overall: OverallScore
    rounds: list[RoundScore]
    configuration: dict
    error: str | None = None
