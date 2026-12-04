from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from ai_judge.contracts import Contract, Text
from ai_judge.phase2.contracts import Identifier, OllamaParameters
from ai_judge.phase3.path_a_contracts import PathARequest

Status = Literal["queued", "running", "succeeded", "failed", "partial", "interrupted"]


class EvaluationError(Exception):
    def __init__(self, code: str, status: int = 422):
        super().__init__(code)
        self.code, self.status = code, status


class EvaluationSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AI_JUDGE_EVALUATION_", env_file=".env", extra="ignore"
    )
    # Evidence reference, supplied only after real hardware acceptance, never via HTTP.
    affordrank_validation_reference: str | None = Field(default=None, min_length=1, max_length=200)
    ollama_release_before_path_b: bool = True


class EvaluationJudges(PathARequest):
    # HTTP decodes JSON before Pydantic validation; use the existing UUID adapter.
    gpt_config_id: Identifier
    claude_config_id: Identifier
    gemini_config_id: Identifier | None = None


class EvaluationRequest(Contract):
    provider: Literal["ollama"] = "ollama"
    model_config_id: Identifier
    subcategory: Text | None = None
    k: int | None = Field(default=None, ge=1, le=500)
    seed: int | None = Field(default=None, ge=0, le=2**63 - 1)
    sampling_job_id: Identifier | None = None
    model_parameters: OllamaParameters | None = None
    sliding_window: bool = False
    path_a: EvaluationJudges
    target_mock: bool = False
    path_b_mock: bool = False

    @model_validator(mode="after")
    def sampling_mode(self):
        if self.sampling_job_id is not None:
            if self.k is not None or self.seed is not None or self.subcategory is not None:
                raise ValueError("sampling_job_id excludes k, seed and subcategory")
        elif self.k is None:
            raise ValueError("k is required when sampling_job_id is absent")
        return self


class Accepted(Contract):
    run_id: UUID
    status: Literal["queued"] = "queued"
    status_url: str


class RunView(Contract):
    run_id: UUID
    status: Status
    stage: str
    total_cases: int | None
    completed_cases: int
    failed_cases: int
    error: str | None
    created_at: datetime
    updated_at: datetime
    finished_at: datetime | None
    lease_expires_at: datetime | None
    configuration: dict
    stages: dict
    target_run_id: UUID | None
    sampling_job_id: UUID | None
    report_id: UUID | None


class RunPage(Contract):
    items: list[RunView]
    limit: int
    offset: int


class ResultPage(Contract):
    total: int = Field(default=0, ge=0)
    items: list[dict]
    limit: int
    offset: int
