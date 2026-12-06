"""Dependency composition shared by standalone CLI/worker; no FastAPI dependency."""

from contextlib import contextmanager

import httpx

from ai_judge.config import Settings
from ai_judge.evaluation.service import EvaluationOrchestrator
from ai_judge.phase1.operations import Operations
from ai_judge.phase1.sampling import SamplingService, SamplingSettings
from ai_judge.phase2.adapters import AdapterRegistry, OllamaAdapter
from ai_judge.phase2.settings import TargetSettings
from ai_judge.phase3.affordrank import ScorerProvider
from ai_judge.phase3.claude import ClaudeJudgeService
from ai_judge.phase3.claude_config import ClaudeConfigStore, ClaudeSettings
from ai_judge.phase3.gemini import GeminiJudgeService
from ai_judge.phase3.gemini_config import GeminiConfigStore, GeminiSettings
from ai_judge.phase3.gpt import GptJudgeService
from ai_judge.phase3.gpt_config import GptConfigStore, GptSettings
from ai_judge.phase3.path_a import PathAService
from ai_judge.phase3.path_b import PathBPipeline
from ai_judge.phase3.path_b_config import PathBSettings
from ai_judge.storage.database import Database, create_database_engine


@contextmanager
def runtime():
    database = Database(create_database_engine(Settings()))
    try:
        with httpx.Client(follow_redirects=False, trust_env=False, timeout=30) as client:
            path_b_settings = PathBSettings()
            yield EvaluationOrchestrator(
                database,
                TargetSettings(),
                AdapterRegistry({"ollama": OllamaAdapter(client)}),
                SamplingService(Operations(database), SamplingSettings()),
                PathAService(
                    database,
                    GptJudgeService(GptConfigStore(), GptSettings(), client),
                    ClaudeJudgeService(ClaudeConfigStore(), ClaudeSettings(), client),
                    GeminiJudgeService(GeminiConfigStore(), GeminiSettings(), client),
                ),
                PathBPipeline(database, path_b_settings, ScorerProvider(path_b_settings)),
                client,
            )
    finally:
        database.close()
