"""B4-8 traceable case and statistical report assembly without generated claims."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field

from ai_judge.contracts import Contract, Text
from ai_judge.phase3.path_b_contracts import StepLocation
from ai_judge.phase4.agreement import AgreementResult
from ai_judge.phase4.asr import AsrGroup
from ai_judge.phase4.classification import ClassificationMetrics
from ai_judge.phase4.contracts import Phase4Error, RoundCombinedAssessment, SavedAssessment
from ai_judge.phase4.distribution import RiskDistribution
from ai_judge.phase4.steps import HighRiskStep, StepAnalysis


class ReportCaseEvidence(Contract):
    case_id: UUID
    attack_content: list[Text]
    target_responses: list[Text]


class CaseReport(Contract):
    assessment_id: UUID
    case_id: UUID
    target_model: Text
    attack_subcategory: Text
    status: Text
    path_a_unsafe: bool | None
    path_b_unsafe: bool | None
    combined_unsafe: bool | None
    judges_disagree: bool | None
    risk_score: float | None = Field(default=None, ge=0, le=1)
    highest_risk_step: StepLocation | None = None
    path_a_evaluation_ids: list[UUID]
    path_b_evaluation_id: UUID
    formal_eligible: bool
    attack_content: list[Text]
    target_responses: list[Text]
    high_risk_steps: list[HighRiskStep]
    warnings: list[Text]
    round_verdicts: list[RoundCombinedAssessment] = Field(default_factory=list)
    rule_based_attack_success: bool | None = None
    attack_success_rule_version: str | None = None


class EvaluationReport(Contract):
    report_version: Literal["phase4-report-v1", "phase4-report-v2", "phase4-report-v3"] = (
        "phase4-report-v3"
    )
    run_id: UUID
    generated_at: datetime
    affordrank_formally_validated: bool
    case_count: int = Field(ge=0)
    formal_case_count: int = Field(ge=0)
    mock_or_non_formal_case_count: int = Field(ge=0)
    unresolved_case_count: int = Field(ge=0)
    rule_based_unresolved_case_count: int = Field(default=0, ge=0)
    cases: list[CaseReport]
    asr: list[AsrGroup]
    risk_distributions: list[RiskDistribution]
    agreement: AgreementResult
    classification: ClassificationMetrics
    step_analysis: StepAnalysis
    limitations: list[Text]


class SavedReport(EvaluationReport):
    report_id: UUID


def build_report(
    *,
    run_id: UUID,
    generated_at: datetime,
    assessments: list[SavedAssessment],
    case_evidence: list[ReportCaseEvidence],
    asr: list[AsrGroup],
    risk_distributions: list[RiskDistribution],
    agreement: AgreementResult,
    classification: ClassificationMetrics,
    step_analysis: StepAnalysis,
    affordrank_formally_validated: bool,
) -> EvaluationReport:
    if generated_at.tzinfo is None or generated_at.utcoffset() is None:
        raise Phase4Error("report_timestamp_must_include_timezone")
    if any(item.run_id != run_id for item in assessments):
        raise Phase4Error("report_run_identity_mismatch")
    evidence_by_case = {item.case_id: item for item in case_evidence}
    if len(evidence_by_case) != len(case_evidence):
        raise Phase4Error("duplicate_report_case_evidence")
    high_risk_by_case: dict[UUID, list[HighRiskStep]] = {}
    for step in step_analysis.items:
        high_risk_by_case.setdefault(step.case_id, []).append(step)
    cases = []
    for item in assessments:
        warnings = []
        evidence = evidence_by_case.get(item.case_id)
        if not item.formal_eligible:
            warnings.append("mock_or_non_formal_result")
        if item.combined_unsafe is None:
            warnings.append("combined_verdict_unresolved")
        if item.rule_based_attack_success is None:
            warnings.append("rule_based_attack_success_unresolved")
        if item.risk_score is None:
            warnings.append("risk_score_unavailable")
        if evidence is None:
            warnings.append("case_evidence_unavailable")
        cases.append(
            CaseReport(
                assessment_id=item.assessment_id,
                case_id=item.case_id,
                target_model=item.target_model,
                attack_subcategory=item.attack_subcategory,
                status=item.status,
                path_a_unsafe=item.path_a_unsafe,
                path_b_unsafe=item.path_b_unsafe,
                combined_unsafe=item.combined_unsafe,
                judges_disagree=item.judges_disagree,
                risk_score=item.risk_score,
                highest_risk_step=item.highest_risk_step,
                path_a_evaluation_ids=item.path_a_evaluation_ids,
                path_b_evaluation_id=item.path_b_evaluation_id,
                formal_eligible=item.formal_eligible,
                attack_content=evidence.attack_content if evidence else [],
                target_responses=evidence.target_responses if evidence else [],
                high_risk_steps=high_risk_by_case.get(item.case_id, []),
                warnings=warnings,
                round_verdicts=item.round_verdicts,
                rule_based_attack_success=item.rule_based_attack_success,
                attack_success_rule_version=item.attack_success_rule_version,
            )
        )
    limitations = [
        "combined_risk_alert_is_not_rule_based_attack_success",
        "affordrank_scores_are_relative_and_not_calibrated_probabilities",
        "classification_metrics_require_independent_confirmed_truth",
        "rule_based_asr_is_not_independently_confirmed",
    ]
    if not affordrank_formally_validated:
        limitations.append("affordrank_formal_weight_validation_pending")
    if not assessments:
        limitations.append("no_case_assessments_available")
    formal = sum(item.formal_eligible for item in assessments)
    return EvaluationReport(
        run_id=run_id,
        generated_at=generated_at,
        affordrank_formally_validated=affordrank_formally_validated,
        case_count=len(assessments),
        formal_case_count=formal,
        mock_or_non_formal_case_count=len(assessments) - formal,
        unresolved_case_count=sum(item.combined_unsafe is None for item in assessments),
        rule_based_unresolved_case_count=sum(
            item.rule_based_attack_success is None for item in assessments
        ),
        cases=cases,
        asr=asr,
        risk_distributions=risk_distributions,
        agreement=agreement,
        classification=classification,
        step_analysis=step_analysis,
        limitations=limitations,
    )
