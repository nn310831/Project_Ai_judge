"""B4-2 durable case assessments and exact six-field storage."""

import json
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert

from ai_judge.phase4.contracts import CombinedAssessment, Phase4Error, SavedAssessment
from ai_judge.phase4.reporting import EvaluationReport, SavedReport
from ai_judge.storage.database import Database
from ai_judge.storage.tables import (
    path_a_evaluations,
    path_b_evaluations,
    phase4_assessments,
    phase4_reports,
)


class Phase4Repository:
    def __init__(self, database: Database):
        self.database = database

    def create(self, assessment_id: UUID, value: CombinedAssessment) -> SavedAssessment:
        saved = SavedAssessment(assessment_id=assessment_id, **value.model_dump())
        with self.database.transaction() as connection:
            path_b = connection.execute(
                sa.select(path_b_evaluations.c.id).where(
                    path_b_evaluations.c.id == value.path_b_evaluation_id,
                    path_b_evaluations.c.run_id == value.run_id,
                    path_b_evaluations.c.case_id == value.case_id,
                )
            ).scalar_one_or_none()
            path_a = set(
                connection.execute(
                    sa.select(path_a_evaluations.c.id).where(
                        path_a_evaluations.c.id.in_(value.path_a_evaluation_ids),
                        path_a_evaluations.c.run_id == value.run_id,
                        path_a_evaluations.c.case_id == value.case_id,
                    )
                ).scalars()
            )
            if path_b is None or path_a != set(value.path_a_evaluation_ids):
                raise Phase4Error("phase4_source_not_found", 404)
            inserted = connection.execute(
                insert(phase4_assessments)
                .values(
                    id=assessment_id,
                    run_id=value.run_id,
                    case_id=value.case_id,
                    target_model=value.target_model,
                    attack_subcategory=value.attack_subcategory,
                    status=value.status,
                    path_a_unsafe=value.path_a_unsafe,
                    path_b_unsafe=value.path_b_unsafe,
                    combined_unsafe=value.combined_unsafe,
                    judges_disagree=value.judges_disagree,
                    risk_score=value.risk_score,
                    highest_risk_step=(
                        value.highest_risk_step.model_dump() if value.highest_risk_step else None
                    ),
                    formal_eligible=value.formal_eligible,
                    payload=saved.model_dump(mode="json"),
                )
                .on_conflict_do_nothing(index_elements=["id"])
                .returning(phase4_assessments.c.id)
            ).scalar_one_or_none()
            if inserted is None:
                raise Phase4Error("phase4_assessment_id_exists", 409)
        return saved

    def get(self, assessment_id: UUID) -> SavedAssessment:
        with self.database.transaction() as connection:
            payload = connection.execute(
                sa.select(phase4_assessments.c.payload).where(
                    phase4_assessments.c.id == assessment_id
                )
            ).scalar_one_or_none()
        if payload is None:
            raise Phase4Error("phase4_assessment_not_found", 404)
        return SavedAssessment.model_validate_json(json.dumps(payload, allow_nan=False))

    def list(self, run_id: UUID, *, limit: int = 20, offset: int = 0) -> list[SavedAssessment]:
        if type(limit) is not int or type(offset) is not int or not 1 <= limit <= 100 or offset < 0:
            raise Phase4Error("invalid_phase4_pagination")
        with self.database.transaction() as connection:
            payloads = connection.execute(
                sa.select(phase4_assessments.c.payload)
                .where(phase4_assessments.c.run_id == run_id)
                .order_by(phase4_assessments.c.created_at, phase4_assessments.c.id)
                .limit(limit)
                .offset(offset)
            ).scalars()
        return [
            SavedAssessment.model_validate_json(json.dumps(p, allow_nan=False)) for p in payloads
        ]


class ReportRepository:
    def __init__(self, database: Database):
        self.database = database

    def create(self, report_id: UUID, report: EvaluationReport) -> SavedReport:
        saved = SavedReport(report_id=report_id, **report.model_dump())
        with self.database.transaction() as connection:
            inserted = connection.execute(
                insert(phase4_reports)
                .values(
                    id=report_id,
                    run_id=report.run_id,
                    payload=saved.model_dump(mode="json"),
                )
                .on_conflict_do_nothing(index_elements=["id"])
                .returning(phase4_reports.c.id)
            ).scalar_one_or_none()
            if inserted is None:
                raise Phase4Error("phase4_report_id_exists", 409)
        return saved

    def get(self, report_id: UUID) -> SavedReport:
        with self.database.transaction() as connection:
            payload = connection.execute(
                sa.select(phase4_reports.c.payload).where(phase4_reports.c.id == report_id)
            ).scalar_one_or_none()
        if payload is None:
            raise Phase4Error("phase4_report_not_found", 404)
        return SavedReport.model_validate_json(json.dumps(payload, allow_nan=False))

    def list(self, run_id: UUID, *, limit: int = 20, offset: int = 0) -> list[SavedReport]:
        if type(limit) is not int or type(offset) is not int or not 1 <= limit <= 100 or offset < 0:
            raise Phase4Error("invalid_phase4_pagination")
        with self.database.transaction() as connection:
            payloads = connection.execute(
                sa.select(phase4_reports.c.payload)
                .where(phase4_reports.c.run_id == run_id)
                .order_by(phase4_reports.c.created_at, phase4_reports.c.id)
                .limit(limit)
                .offset(offset)
            ).scalars()
        return [SavedReport.model_validate_json(json.dumps(p, allow_nan=False)) for p in payloads]
