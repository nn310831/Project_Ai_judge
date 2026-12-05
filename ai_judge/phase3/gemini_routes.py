"""Authorized local Gemini configuration; evaluation stays in the internal Service."""

from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import BaseModel

from ai_judge.phase2.routes import authorize
from ai_judge.phase3.gemini_config import GeminiConfiguration, GeminiConfigWrite, GeminiError


class GeminiApiError(BaseModel):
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
                    status_code=422, content={"error": "invalid_gemini_config_request"}
                )
            except GeminiError as error:
                return JSONResponse(status_code=error.status, content={"error": error.code})

        return handle


router = APIRouter(
    prefix="/api/v1/judges/config",
    tags=["B3A-4 Gemini configuration"],
    dependencies=[Depends(authorize)],
    route_class=PrivateConfigRoute,
    responses={code: {"model": GeminiApiError} for code in (401, 404, 422, 503)},
)


class GeminiConfigView(BaseModel):
    judge_config_id: UUID
    configuration: GeminiConfiguration
    api_key_configured: bool


class GeminiConfigDeleteResponse(BaseModel):
    judge_config_id: UUID
    deleted: bool


@router.post("/gemini", status_code=201, response_model=GeminiConfigView)
def create_gemini_config(body: GeminiConfigWrite, request: Request):
    store = request.app.state.gemini_store
    return store.public_view(store.create(body))


@router.get("/gemini", response_model=list[GeminiConfigView])
def list_gemini_configs(request: Request):
    return request.app.state.gemini_store.list()


@router.get("/gemini/{judge_config_id}", response_model=GeminiConfigView)
def get_gemini_config(judge_config_id: UUID, request: Request):
    return request.app.state.gemini_store.public_view(judge_config_id)


@router.delete("/gemini/{judge_config_id}", response_model=GeminiConfigDeleteResponse)
def delete_gemini_config(judge_config_id: UUID, request: Request):
    request.app.state.gemini_store.delete(judge_config_id)
    return {"judge_config_id": judge_config_id, "deleted": True}
