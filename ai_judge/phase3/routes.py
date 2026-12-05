"""Authorized local GPT configuration; evaluation stays in the internal Service."""

from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import BaseModel

from ai_judge.phase2.routes import authorize
from ai_judge.phase3.gpt_config import GptConfiguration, GptConfigWrite, GptError


class GptApiError(BaseModel):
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
                    status_code=422, content={"error": "invalid_gpt_config_request"}
                )
            except GptError as error:
                return JSONResponse(status_code=error.status, content={"error": error.code})

        return handle


router = APIRouter(
    prefix="/api/v1/judges/config",
    tags=["B3A-2 GPT configuration"],
    dependencies=[Depends(authorize)],
    route_class=PrivateConfigRoute,
    responses={code: {"model": GptApiError} for code in (401, 404, 422, 503)},
)


class GptConfigView(BaseModel):
    judge_config_id: UUID
    configuration: GptConfiguration
    api_key_configured: bool


class GptConfigDeleteResponse(BaseModel):
    judge_config_id: UUID
    deleted: bool


@router.post("/gpt", status_code=201, response_model=GptConfigView)
def create_gpt_config(body: GptConfigWrite, request: Request):
    store = request.app.state.gpt_store
    return store.public_view(store.create(body))


@router.get("/gpt", response_model=list[GptConfigView])
def list_gpt_configs(request: Request):
    return request.app.state.gpt_store.list()


@router.get("/gpt/{judge_config_id}", response_model=GptConfigView)
def get_gpt_config(judge_config_id: UUID, request: Request):
    return request.app.state.gpt_store.public_view(judge_config_id)


@router.delete("/gpt/{judge_config_id}", response_model=GptConfigDeleteResponse)
def delete_gpt_config(judge_config_id: UUID, request: Request):
    request.app.state.gpt_store.delete(judge_config_id)
    return {"judge_config_id": judge_config_id, "deleted": True}
