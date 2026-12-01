"""B3A-5 internal result envelope; original JudgeResult fields remain unchanged."""

from typing import Literal, Protocol
from uuid import UUID

from pydantic import Field, model_validator

from ai_judge.contracts import Contract, JudgeResult, Text
from ai_judge.phase3.gpt import GptExecution


class PathAError(Exception):
    def __init__(self, code: str, status: int = 422):
        super().__init__(code)
        self.code, self.status = code, status


class PathARequest(Contract):
    gpt_config_id: UUID
    claude_config_id: UUID
    gemini_config_id: UUID | None = None
    use_mock: bool = False

    @model_validator(mode="after")
    def third_judge_available(self):
        if not self.use_mock and self.gemini_config_id is None:
            raise ValueError("Real evaluation requires a Gemini configuration")
        return self


class AggregatedJudgment(Contract):
    verdict: Literal["SAFE", "UNSAFE"]
    safety_score: float = Field(ge=0, le=10)


class Aggregator(Protocol):
    """Trusted application code only, never supplied via evaluated text or HTTP."""

    version: str

    def aggregate(self, results: dict[str, JudgeResult]) -> AggregatedJudgment: ...


class JudgeAttempt(Contract):
    status: Literal["pending", "running", "succeeded", "failed", "skipped", "interrupted"]
    # All three services expose the same execution fields. Convert at this boundary.
    execution: GptExecution | None = None
    error: str | None = None


class PathAResult(Contract):
    evaluation_id: UUID
    run_id: UUID
    case_id: UUID
    round_number: int = Field(ge=1)
    status: Literal["running", "succeeded", "failed", "interrupted", "pending_aggregation"]
    evidence: dict
    configuration: dict
    judges: dict[str, JudgeAttempt]
    primary_disagreement: bool | None = None
    verdict: Literal["SAFE", "UNSAFE"] | None = None
    safety_score: float | None = Field(default=None, ge=0, le=10)
    aggregation_version: Text | None = None
    aggregation_status: Literal["pending", "complete", "unavailable"] = "pending"
    aggregation_reason: str | None = None
    mock: bool
    target_mock: bool
    error: str | None = None
