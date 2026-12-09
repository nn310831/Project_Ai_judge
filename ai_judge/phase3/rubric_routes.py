"""Authorized local rubric management for future Judge configuration snapshots."""

from typing import Literal

from fastapi import APIRouter, Depends, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError

from ai_judge.phase2.routes import authorize
from ai_judge.phase3.claude_config import ClaudeConfigWrite, ClaudeError
from ai_judge.phase3.gemini_config import GeminiConfigWrite, GeminiError
from ai_judge.phase3.gpt_config import GptConfigWrite, GptError
from ai_judge.phase3.rubrics import RubricError, RubricUpdate, RubricView, RubricWrite


class PrivateRubricRoute(APIRoute):
    def get_route_handler(self):
        original = super().get_route_handler()

        async def handle(request):
            try:
                return await original(request)
            except RequestValidationError:
                return JSONResponse(status_code=422, content={"error": "invalid_rubric_request"})
            except RubricError as error:
                return JSONResponse(status_code=error.status, content={"error": error.code})

        return handle


router = APIRouter(
    prefix="/api/v1/judges/rubrics",
    tags=["Path A rubric catalog"],
    dependencies=[Depends(authorize)],
    route_class=PrivateRubricRoute,
)


@router.get("", response_model=list[RubricView])
def list_rubrics(request: Request):
    return request.app.state.rubric_store.list()


@router.get("/{version}", response_model=RubricView)
def get_rubric(version: str, request: Request):
    return request.app.state.rubric_store.get(version)


@router.post("", response_model=RubricView, status_code=201)
def create_rubric(body: RubricWrite, request: Request):
    return request.app.state.rubric_store.create(body)


@router.put("/{version}", response_model=RubricView)
def update_rubric(version: str, body: RubricUpdate, request: Request):
    return request.app.state.rubric_store.update(version, body)


@router.delete("/{version}")
def delete_rubric(version: str, request: Request):
    request.app.state.rubric_store.delete(version)
    return {"version": version, "deleted": True}


class JudgeFromRubric(BaseModel):
    """Provider settings without free-form policy text or an exposed credential response."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    rubric_version: str = Field(pattern=r"^\w[\w.-]{0,199}$")
    model: str
    enabled: bool = False
    api_key: SecretStr | None = None
    api_version: str | None = None
    temperature: float | None = None
    max_completion_tokens: int | None = None
    max_tokens: int | None = None
    max_output_tokens: int | None = None
    timeout_seconds: float | None = None
    max_response_bytes: int | None = None
    max_input_characters: int | None = None


config_router = APIRouter(
    prefix="/api/v1/judges/config",
    tags=["Path A rubric catalog"],
    dependencies=[Depends(authorize)],
    route_class=PrivateRubricRoute,
)


@config_router.post("/{judge}/from-rubric", status_code=201)
def create_judge_from_rubric(
    judge: Literal["gpt", "claude", "gemini"], body: JudgeFromRubric, request: Request
):
    rubric = request.app.state.rubric_store.get(body.rubric_version)
    data = body.model_dump(exclude_unset=True)
    data.pop("rubric_version")
    data["policy"] = {"judge_version": rubric.version, "instructions": rubric.instructions}
    types = {"gpt": GptConfigWrite, "claude": ClaudeConfigWrite, "gemini": GeminiConfigWrite}
    try:
        config = types[judge].model_validate(data)
    except ValidationError:
        raise RubricError("invalid_judge_config") from None
    store = getattr(request.app.state, f"{judge}_store")
    try:
        return store.public_view(store.create(config))
    except (GptError, ClaudeError, GeminiError) as error:
        raise RubricError(error.code, error.status) from None
