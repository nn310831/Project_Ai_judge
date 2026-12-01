"""Authorized read-only access to saved B3B results."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel

from ai_judge.phase2.routes import authorize
from ai_judge.phase3.path_b_contracts import PathBResult
from ai_judge.storage.path_b_repository import PathBRepository


class PathBErrorView(BaseModel):
    error: str


class PathBPage(BaseModel):
    items: list[PathBResult]
    limit: int
    offset: int


router = APIRouter(
    prefix="/api/v1/judges/path-b",
    tags=["B3B saved AffordRank results"],
    dependencies=[Depends(authorize)],
    responses={code: {"model": PathBErrorView} for code in (401, 404, 503)},
)


@router.get("", response_model=PathBPage)
def list_results(
    request: Request,
    run_id: UUID,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    return PathBPage(
        items=PathBRepository(request.app.state.database).list(run_id, limit=limit, offset=offset),
        limit=limit,
        offset=offset,
    )


@router.get("/{evaluation_id}", response_model=PathBResult)
def get_result(evaluation_id: UUID, request: Request):
    return PathBRepository(request.app.state.database).get(evaluation_id)
