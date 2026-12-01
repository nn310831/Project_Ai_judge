"""Read saved Path A results only. Execution is an internal worker/CLI operation."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel

from ai_judge.phase2.routes import authorize
from ai_judge.phase3.path_a_contracts import PathAResult
from ai_judge.storage.path_a_repository import PathARepository


class ErrorView(BaseModel):
    error: str


class PathAPage(BaseModel):
    items: list[PathAResult]
    limit: int
    offset: int


router = APIRouter(
    prefix="/api/v1/judges/path-a",
    tags=["B3A-5 saved Path A results"],
    dependencies=[Depends(authorize)],
    responses={code: {"model": ErrorView} for code in (401, 404, 503)},
)


@router.get("", response_model=PathAPage)
def list_results(
    request: Request,
    run_id: UUID,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    return PathAPage(
        items=PathARepository(request.app.state.database).list(run_id, limit=limit, offset=offset),
        limit=limit,
        offset=offset,
    )


@router.get("/{evaluation_id}", response_model=PathAResult)
def get_result(evaluation_id: UUID, request: Request):
    return PathARepository(request.app.state.database).get(evaluation_id)
