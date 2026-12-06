from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import BaseModel

from ai_judge.evaluation import queries
from ai_judge.evaluation.contracts import (
    Accepted,
    EvaluationRequest,
    ResultPage,
    RunPage,
    RunView,
    Status,
)
from ai_judge.phase2.routes import authorize


class EvaluationRoute(APIRoute):
    def get_route_handler(self):
        original = super().get_route_handler()

        async def handle(request):
            try:
                return await original(request)
            except RequestValidationError:
                return JSONResponse(
                    status_code=422, content={"error": "invalid_evaluation_request"}
                )

        return handle


router = APIRouter(
    prefix="/api/v1/evaluations",
    route_class=EvaluationRoute,
    tags=["E2E-1A"],
    dependencies=[Depends(authorize)],
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Mock or endpoint forbidden"},
        404: {"description": "Record not found"},
        409: {"description": "Duplicate run ID"},
        422: {"description": "Invalid configuration"},
        503: {"description": "Required service unavailable"},
    },
)


class SamplingDeleteResponse(BaseModel):
    sampling_job_id: UUID
    deleted: bool


class RunDeleteResponse(BaseModel):
    run_id: UUID
    deleted: bool


@router.post("/start", status_code=202, response_model=Accepted)
def start(body: EvaluationRequest, request: Request, x_job_id: UUID | None = Header(default=None)):
    identifier = request.app.state.evaluations.submit(body, x_job_id)
    return Accepted(run_id=identifier, status_url=f"/api/v1/evaluations/{identifier}")


@router.get("", response_model=RunPage)
def list_runs(
    request: Request,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status: Status | None = None,
):
    return RunPage(
        items=request.app.state.evaluations.repository.list(limit, offset, status),
        limit=limit,
        offset=offset,
    )


@router.get("/resources")
def resources(
    request: Request,
    model_config_id: UUID | None = None,
    gpt_config_id: UUID | None = None,
    claude_config_id: UUID | None = None,
    gemini_config_id: UUID | None = None,
):
    return queries.readiness(
        request.app.state.evaluations,
        model_config_id,
        {
            "gpt_config_id": gpt_config_id,
            "claude_config_id": claude_config_id,
            "gemini_config_id": gemini_config_id,
        },
    )


@router.get("/catalog/{kind}")
def catalog(
    kind: Literal["categories", "models", "samples"],
    request: Request,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    return queries.inventory(request.app.state.evaluations, kind, limit, offset)


@router.get("/catalog/samples/{sampling_job_id}")
def sampling_detail(sampling_job_id: UUID, request: Request):
    return queries.sampling_detail(request.app.state.evaluations, sampling_job_id)


@router.delete("/catalog/samples/{sampling_job_id}", response_model=SamplingDeleteResponse)
def delete_sampling(sampling_job_id: UUID, request: Request):
    return queries.delete_sampling(request.app.state.evaluations, sampling_job_id)


@router.get("/{run_id}", response_model=RunView)
def status(run_id: UUID, request: Request):
    repository = request.app.state.evaluations.repository
    return repository.view(repository.get(run_id))


@router.delete("/{run_id}", response_model=RunDeleteResponse)
def delete_run(run_id: UUID, request: Request):
    return request.app.state.evaluations.repository.delete(run_id)


@router.get("/{run_id}/results", response_model=ResultPage)
def results(
    run_id: UUID,
    request: Request,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    case_id: UUID | None = None,
    subcategory: str | None = Query(None, min_length=1, max_length=1000),
    path_a_verdict: Literal["SAFE", "UNSAFE", "unresolved"] | None = None,
    path_b_verdict: Literal["SAFE", "UNSAFE", "unresolved"] | None = None,
    combined_verdict: Literal["SAFE", "UNSAFE", "unresolved"] | None = None,
    has_error: bool | None = None,
    risk_min: float | None = Query(None, ge=0, le=1),
    risk_max: float | None = Query(None, ge=0, le=1),
    sort: Literal["position", "risk_desc"] = "position",
):
    return queries.results(
        request.app.state.evaluations,
        run_id,
        limit,
        offset,
        case_id=case_id,
        subcategory=subcategory,
        path_a_verdict=path_a_verdict,
        path_b_verdict=path_b_verdict,
        combined_verdict=combined_verdict,
        has_error=has_error,
        risk_min=risk_min,
        risk_max=risk_max,
        sort=sort,
    )


@router.get("/{run_id}/results/{case_id}")
def case_result(run_id: UUID, case_id: UUID, request: Request):
    return queries.case_result(request.app.state.evaluations, run_id, case_id)


@router.get("/{run_id}/results/{case_id}/rounds")
def rounds(
    run_id: UUID,
    case_id: UUID,
    request: Request,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    service = request.app.state.evaluations
    service.repository.get(run_id)
    return {
        "items": service.runs.rounds(run_id, case_id, limit, offset),
        "limit": limit,
        "offset": offset,
    }


@router.get("/{run_id}/metrics")
def metrics(run_id: UUID, request: Request):
    return queries.report(request.app.state.evaluations, run_id, metrics=True)


@router.get("/{run_id}/report")
def report(run_id: UUID, request: Request):
    return queries.report(request.app.state.evaluations, run_id)


def register_error_handlers(app):
    from ai_judge.evaluation.contracts import EvaluationError
    from ai_judge.phase3.claude_config import ClaudeError
    from ai_judge.phase3.gemini_config import GeminiError
    from ai_judge.phase3.gpt_config import GptError

    async def handler(request, error):
        return JSONResponse(status_code=error.status, content={"error": error.code})

    for error in (EvaluationError, ClaudeError, GeminiError, GptError):
        app.add_exception_handler(error, handler)
