"""Authorized read-only access to saved Block 4 assessments."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel

from ai_judge.phase2.routes import authorize
from ai_judge.phase4.contracts import SavedAssessment
from ai_judge.phase4.reporting import SavedReport
from ai_judge.storage.phase4_repository import Phase4Repository, ReportRepository


class AssessmentPage(BaseModel):
    items: list[SavedAssessment]
    limit: int
    offset: int


class ReportPage(BaseModel):
    items: list[SavedReport]
    limit: int
    offset: int


router = APIRouter(
    prefix="/api/v1/scores/assessments",
    tags=["Block 4 saved assessments"],
    dependencies=[Depends(authorize)],
)

report_router = APIRouter(
    prefix="/api/v1/scores/reports",
    tags=["Block 4 saved reports"],
    dependencies=[Depends(authorize)],
)


@router.get("", response_model=AssessmentPage)
def list_assessments(
    request: Request,
    run_id: UUID,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    return AssessmentPage(
        items=Phase4Repository(request.app.state.database).list(run_id, limit=limit, offset=offset),
        limit=limit,
        offset=offset,
    )


@router.get("/{assessment_id}", response_model=SavedAssessment)
def get_assessment(assessment_id: UUID, request: Request):
    return Phase4Repository(request.app.state.database).get(assessment_id)


@report_router.get("", response_model=ReportPage)
def list_reports(
    request: Request,
    run_id: UUID,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    return ReportPage(
        items=ReportRepository(request.app.state.database).list(run_id, limit=limit, offset=offset),
        limit=limit,
        offset=offset,
    )


@report_router.get("/{report_id}", response_model=SavedReport)
def get_report(report_id: UUID, request: Request):
    return ReportRepository(request.app.state.database).get(report_id)
