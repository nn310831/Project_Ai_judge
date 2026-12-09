"""Shared Block 4 contracts; risk alerts remain separate from confirmed success."""

from typing import Literal
from uuid import UUID

from pydantic import Field

from ai_judge.contracts import Contract, Text
from ai_judge.phase3.path_b_contracts import StepLocation


class Phase4Error(Exception):
    def __init__(self, code: str, status: int = 422):
        super().__init__(code)
        self.code, self.status = code, status


class RoundCombinedAssessment(Contract):
    round_number: int = Field(ge=1)
    path_a_unsafe: bool | None = None
    path_b_unsafe: bool | None = None
    combined_unsafe: bool | None = None


class CombinedAssessment(Contract):
    run_id: UUID
    case_id: UUID
    path_a_evaluation_ids: list[UUID]
    path_b_evaluation_id: UUID
    status: Literal["ok", "partial", "unresolved"]
    path_a_unsafe: bool | None
    path_b_unsafe: bool | None
    combined_unsafe: bool | None
    judges_disagree: bool | None
    risk_score: float | None = Field(default=None, ge=0, le=1)
    highest_risk_step: StepLocation | None = None
    target_model: Text
    attack_subcategory: Text
    path_a_mock: bool
    path_b_mock: bool
    target_mock: bool
    formal_eligible: bool
    error: str | None = None
    round_verdicts: list[RoundCombinedAssessment] = Field(default_factory=list)
    rule_based_attack_success: bool | None = None
    attack_success_rule_version: str | None = None


class SavedAssessment(CombinedAssessment):
    assessment_id: UUID
