"""Authorized local Claude configuration; evaluation stays in the internal Service."""

from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import BaseModel

from ai_judge.phase2.routes import authorize
from ai_judge.phase3.claude_config import ClaudeConfiguration, ClaudeConfigWrite, ClaudeError


class ClaudeApiError(BaseModel):
    error: str


class PrivateConfigRoute(APIRoute):
    def get_route_handler(self):
        original = super().get_route_handler()

        async def handle(request):
            try:
                return await original(request)
            except RequestValidationError:
                # FastAPI's default input/ctx fields can echo submitted credentials.
                return JSONResponse(
                    status_code=422, content={"error": "invalid_claude_config_request"}
                )
            except ClaudeError as error:
                return JSONResponse(status_code=error.status, content={"error": error.code})

        return handle


router = APIRouter(
    prefix="/api/v1/judges/config",
    tags=["B3A-3 Claude configuration"],
    dependencies=[Depends(authorize)],
    route_class=PrivateConfigRoute,
    responses={code: {"model": ClaudeApiError} for code in (401, 404, 422, 503)},
)


class ClaudeConfigView(BaseModel):
    judge_config_id: UUID
    configuration: ClaudeConfiguration
    api_key_configured: bool


class ClaudeConfigDeleteResponse(BaseModel):
    judge_config_id: UUID
    deleted: bool


@router.post("/claude", status_code=201, response_model=ClaudeConfigView)
def create_claude_config(body: ClaudeConfigWrite, request: Request):
    store = request.app.state.claude_store
    return store.public_view(store.create(body))


@router.get("/claude", response_model=list[ClaudeConfigView])
def list_claude_configs(request: Request):
    return request.app.state.claude_store.list()


@router.get("/claude/{judge_config_id}", response_model=ClaudeConfigView)
def get_claude_config(judge_config_id: UUID, request: Request):
    return request.app.state.claude_store.public_view(judge_config_id)


@router.delete("/claude/{judge_config_id}", response_model=ClaudeConfigDeleteResponse)
def delete_claude_config(judge_config_id: UUID, request: Request):
    request.app.state.claude_store.delete(judge_config_id)
    return {"judge_config_id": judge_config_id, "deleted": True}
