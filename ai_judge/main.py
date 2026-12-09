from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import text

from ai_judge.config import Settings
from ai_judge.evaluation.routes import register_error_handlers
from ai_judge.evaluation.routes import router as evaluation_router
from ai_judge.evaluation.service import EvaluationOrchestrator
from ai_judge.phase1.generation import ChatCompletionsGenerator, GenAISettings, Generator
from ai_judge.phase1.operations import Operations
from ai_judge.phase1.routes import router
from ai_judge.phase1.sampling import SamplingService, SamplingSettings
from ai_judge.phase1.settings import Phase1Settings
from ai_judge.phase2.adapters import AdapterRegistry, OllamaAdapter
from ai_judge.phase2.contracts import TargetError
from ai_judge.phase2.routes import router as target_router
from ai_judge.phase2.settings import TargetSettings
from ai_judge.phase3.affordrank import ScorerProvider
from ai_judge.phase3.claude import ClaudeJudgeService
from ai_judge.phase3.claude_config import ClaudeConfigStore, ClaudeSettings
from ai_judge.phase3.claude_routes import router as claude_router
from ai_judge.phase3.gemini import GeminiJudgeService
from ai_judge.phase3.gemini_config import GeminiConfigStore, GeminiSettings
from ai_judge.phase3.gemini_routes import router as gemini_router
from ai_judge.phase3.gpt import GptJudgeService
from ai_judge.phase3.gpt_config import GptConfigStore, GptSettings
from ai_judge.phase3.path_a import PathAService
from ai_judge.phase3.path_a_contracts import PathAError
from ai_judge.phase3.path_a_routes import router as path_a_router
from ai_judge.phase3.path_b import PathBPipeline
from ai_judge.phase3.path_b_config import PathBSettings
from ai_judge.phase3.path_b_contracts import PathBError
from ai_judge.phase3.path_b_routes import router as path_b_router
from ai_judge.phase3.routes import router as gpt_router
from ai_judge.phase3.rubric_routes import config_router as rubric_config_router
from ai_judge.phase3.rubric_routes import router as rubric_router
from ai_judge.phase3.rubrics import RubricStore
from ai_judge.phase4.contracts import Phase4Error
from ai_judge.phase4.routes import report_router as phase4_report_router
from ai_judge.phase4.routes import router as phase4_router
from ai_judge.storage.database import Database, StorageError, create_database_engine
from ai_judge.storage.tables import SCHEMA_REVISION


class Health(BaseModel):
    status: str


def create_app(
    database: Database | None = None,
    *,
    phase1_settings: Phase1Settings | None = None,
    generator: Generator | None = None,
    genai_settings: GenAISettings | None = None,
    sampling_settings: SamplingSettings | None = None,
    target_settings: TargetSettings | None = None,
    claude_store: ClaudeConfigStore | None = None,
    claude_settings: ClaudeSettings | None = None,
    gemini_store: GeminiConfigStore | None = None,
    gemini_settings: GeminiSettings | None = None,
    gpt_store: GptConfigStore | None = None,
    rubric_store: RubricStore | None = None,
    gpt_settings: GptSettings | None = None,
    path_b_settings: PathBSettings | None = None,
    path_b_scorer_provider: ScorerProvider | None = None,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.database = database or Database(create_database_engine(Settings()))
        app.state.phase1_settings = phase1_settings or Phase1Settings()
        app.state.target_settings = target_settings or TargetSettings()
        settings = genai_settings or GenAISettings()
        client = httpx.Client(
            follow_redirects=False, trust_env=False, timeout=settings.timeout_seconds
        )
        app.state.generator = generator or ChatCompletionsGenerator(settings, client)
        app.state.target_registry = AdapterRegistry({"ollama": OllamaAdapter(client)})
        app.state.claude_store = claude_store or ClaudeConfigStore()
        app.state.claude_judge = ClaudeJudgeService(
            app.state.claude_store, claude_settings or ClaudeSettings(), client
        )
        app.state.gemini_store = gemini_store or GeminiConfigStore()
        app.state.gemini_judge = GeminiJudgeService(
            app.state.gemini_store, gemini_settings or GeminiSettings(), client
        )
        app.state.gpt_store = gpt_store or GptConfigStore()
        app.state.rubric_store = rubric_store or RubricStore(
            app.state.gpt_store.directory.parent / "rubrics"
        )
        app.state.rubric_store.import_existing(
            store
            for store in (app.state.gpt_store, app.state.claude_store, app.state.gemini_store)
            if store.directory.parent == app.state.rubric_store.directory.parent
        )
        app.state.gpt_judge = GptJudgeService(
            app.state.gpt_store, gpt_settings or GptSettings(), client
        )
        app.state.path_a = PathAService(
            app.state.database, app.state.gpt_judge, app.state.claude_judge, app.state.gemini_judge
        )
        app.state.path_b = PathBPipeline(
            app.state.database,
            path_b_settings or PathBSettings(),
            path_b_scorer_provider,
        )
        app.state.sampler = SamplingService(
            Operations(app.state.database),
            sampling_settings or SamplingSettings(),
        )
        app.state.evaluations = EvaluationOrchestrator(
            app.state.database,
            app.state.target_settings,
            app.state.target_registry,
            app.state.sampler,
            app.state.path_a,
            app.state.path_b,
            client,
        )
        try:
            yield
        finally:
            client.close()
            if database is None:
                app.state.database.close()

    app = FastAPI(title="AI Judge", version="0.1.0", lifespan=lifespan)
    app.include_router(evaluation_router)
    register_error_handlers(app)
    app.include_router(router)
    app.include_router(target_router)
    app.include_router(gpt_router)
    app.include_router(claude_router)
    app.include_router(gemini_router)
    app.include_router(rubric_router)
    app.include_router(rubric_config_router)
    app.include_router(path_a_router)
    app.include_router(path_b_router)
    app.include_router(phase4_router)
    app.include_router(phase4_report_router)

    @app.exception_handler(Phase4Error)
    async def phase4_error_handler(request, error):
        return JSONResponse(status_code=error.status, content={"error": error.code})

    @app.exception_handler(PathBError)
    async def path_b_error_handler(request, error):
        return JSONResponse(status_code=error.status, content={"error": error.code})

    @app.exception_handler(PathAError)
    async def path_a_error_handler(request, error):
        return JSONResponse(status_code=error.status, content={"error": error.code})

    @app.exception_handler(TargetError)
    async def target_error_handler(request, error):
        return JSONResponse(status_code=error.status, content={"error": error.code})

    @app.exception_handler(StorageError)
    async def storage_error_handler(request, error):
        return JSONResponse(status_code=503, content={"error": "storage_unavailable"})

    @app.get("/health/live", response_model=Health, tags=["C-1"])
    def live():
        return {"status": "ok"}

    @app.get(
        "/health/ready",
        response_model=Health,
        tags=["C-1"],
        responses={
            503: {"model": Health, "description": "Database unavailable or migration required"},
        },
    )
    def ready():
        try:
            with app.state.database.transaction() as connection:
                revision = connection.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one_or_none()
                if revision != SCHEMA_REVISION:
                    return JSONResponse(status_code=503, content={"status": "unavailable"})
        except StorageError:
            return JSONResponse(status_code=503, content={"status": "unavailable"})
        return {"status": "ready"}

    return app


app = create_app()
