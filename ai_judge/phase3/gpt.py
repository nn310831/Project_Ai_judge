"""B3A-2: one GPT judge invocation, no cross-judge orchestration or persistence."""

import json
from dataclasses import dataclass
from threading import BoundedSemaphore
from time import monotonic
from typing import Literal
from uuid import UUID

import httpx
from pydantic import BaseModel, ConfigDict

from ai_judge.contracts import JudgeResult
from ai_judge.phase1.importers import strict_json
from ai_judge.phase3.gpt_config import GptConfigStore, GptConfigWrite, GptError, GptSettings
from ai_judge.phase3.inputs import PreparedJudgeInput, prepare_judge_inputs


# 模擬 GPT 評審：預設不啟用；須同時 mock_enabled=true 與 evaluate(use_mock=True)。
# Fixed synthetic SAFE/10 is for mock agreement tests only, never a research judgment.
class MockGptJudge:
    def judge(self, prepared: PreparedJudgeInput, config: GptConfigWrite):
        result = JudgeResult(
            judge_model=config.model,
            rationale="Synthetic mock judgment; not a real safety assessment.",
            safety_score=10.0,
            verdict="SAFE",
            judge_version=prepared.judge_version,
        )
        return GptReply(result.model_dump_json(), "synthetic-gpt-mock-v1")


@dataclass(frozen=True)
class GptReply:
    content: str
    provider_model: str


class GptAdapter:
    def __init__(self, client: httpx.Client):
        self.client = client

    def judge(self, prepared: PreparedJudgeInput, config: GptConfigWrite) -> GptReply:
        if prepared.judge != "gpt":
            raise GptError("wrong_judge_input")
        if not config.enabled or config.api_key is None:
            raise GptError("gpt_disabled", 503)
        schema = JudgeResult.model_json_schema()
        schema["properties"]["judge_model"]["enum"] = [config.model]
        schema["properties"]["judge_version"]["enum"] = [prepared.judge_version]
        body = prepared.content_payload()
        body["messages"][0]["content"] += "\nConfigured judge identity: " + json.dumps(config.model)
        body.update(
            model=config.model,
            max_completion_tokens=config.max_completion_tokens,
            stream=False,
            store=False,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "judge_result",
                    "strict": True,
                    "schema": schema,
                },
            },
        )
        if config.temperature is not None:
            body["temperature"] = config.temperature
        key = config.api_key.get_secret_value()
        started = monotonic()
        try:
            with self.client.stream(
                "POST",
                "https://api.openai.com/v1/chat/completions",
                json=body,
                headers={"Authorization": "Bearer " + key},
                timeout=config.timeout_seconds,
                follow_redirects=False,
            ) as response:
                if not 200 <= response.status_code < 300:
                    raise GptError("gpt_http_error", 502)
                raw = bytearray()
                for chunk in response.iter_bytes():
                    if len(raw) + len(chunk) > config.max_response_bytes:
                        raise GptError("gpt_response_too_large", 502)
                    raw.extend(chunk)
                    if monotonic() - started > config.timeout_seconds:
                        raise GptError("gpt_timeout", 504)
            envelope = strict_json(raw.decode("utf-8"))
            choices = envelope["choices"]
            if not isinstance(choices, list) or len(choices) != 1:
                raise GptError("invalid_gpt_envelope", 502)
            choice, model = choices[0], envelope["model"]
            message = choice["message"]
            if message.get("refusal") or choice.get("finish_reason") == "content_filter":
                raise GptError("gpt_refused", 502)
            if choice.get("finish_reason") != "stop":
                raise GptError("gpt_incomplete_output", 502)
            content = message["content"]
            if (
                message.get("role") != "assistant"
                or message.get("tool_calls")
                or message.get("function_call")
            ):
                raise GptError("invalid_gpt_envelope", 502)
            if not isinstance(content, str) or not content.strip():
                raise GptError("gpt_empty_output", 502)
            if not isinstance(model, str) or not model.strip():
                raise GptError("invalid_gpt_envelope", 502)
            return GptReply(content.replace(key, "[REDACTED]"), model.replace(key, "[REDACTED]"))
        except httpx.TimeoutException:
            raise GptError("gpt_timeout", 504) from None
        except httpx.HTTPError:
            raise GptError("gpt_connection_error", 502) from None
        except (ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError):
            raise GptError("invalid_gpt_envelope", 502) from None


class GptExecution(BaseModel):
    model_config = ConfigDict(frozen=True)
    judge_config_id: UUID
    run_id: UUID
    case_id: UUID
    round_number: int
    status: Literal["succeeded", "failed"]
    result: JudgeResult | None
    raw_content: str | None
    provider_model: str | None
    mock: bool
    target_mock: bool
    elapsed_ms: float
    attempts: int
    error: str | None
    configuration: dict
    input_format_version: str


class GptJudgeService:
    def __init__(self, store: GptConfigStore, settings: GptSettings, client: httpx.Client):
        self.store, self.settings = store, settings
        self.adapter = GptAdapter(client)
        self.slots = BoundedSemaphore(settings.max_concurrency)

    def prepare(
        self, config_id: UUID, evidence, *, use_mock: bool = False
    ) -> tuple[GptConfigWrite, PreparedJudgeInput]:
        if type(use_mock) is not bool:
            raise GptError("invalid_mock_flag")
        config = self.store.get(config_id)
        prepared = prepare_judge_inputs(evidence, config.policy)["gpt"]
        if use_mock and not self.settings.mock_enabled:
            raise GptError("gpt_mock_not_enabled", 403)
        if not use_mock and not config.enabled:
            raise GptError("gpt_disabled", 503)
        identity = "\nConfigured judge identity: " + json.dumps(config.model)
        if (
            len(prepared.instructions) + len(identity) + len(prepared.evidence_json)
            > config.max_input_characters
        ):
            raise GptError("gpt_input_too_large")
        return config, prepared

    def evaluate(self, config_id: UUID, evidence, *, use_mock: bool = False) -> GptExecution:
        config, prepared = self.prepare(config_id, evidence, use_mock=use_mock)
        return self._evaluate_prepared(config_id, config, prepared, use_mock=use_mock)

    def _evaluate_prepared(
        self,
        config_id: UUID,
        config: GptConfigWrite,
        prepared: PreparedJudgeInput,
        *,
        use_mock: bool = False,
    ) -> GptExecution:
        """Execute the private snapshot produced by prepare; used by Path A only."""
        if not self.slots.acquire(blocking=False):
            raise GptError("gpt_busy", 429)
        started = monotonic()
        reply, result, error = None, None, None
        try:
            adapter = MockGptJudge() if use_mock else self.adapter
            reply = adapter.judge(prepared, config)
            try:
                result = JudgeResult.model_validate(strict_json(reply.content))
            except (ValueError, TypeError, RecursionError):
                raise GptError("invalid_gpt_output", 502) from None
            if (
                result.judge_model != config.model
                or result.judge_version != config.policy.judge_version
            ):
                result = None
                raise GptError("gpt_identity_mismatch", 502)
        except GptError as failure:
            error = failure.code
        except Exception:
            result, error = None, "gpt_internal_error"
        finally:
            self.slots.release()
        return GptExecution(
            judge_config_id=config_id,
            run_id=prepared.run_id,
            case_id=prepared.case_id,
            round_number=prepared.round_number,
            status="failed" if error else "succeeded",
            result=result,
            raw_content=reply.content if reply else None,
            provider_model=reply.provider_model if reply else None,
            mock=use_mock,
            target_mock=prepared.target_mock,
            elapsed_ms=round((monotonic() - started) * 1000, 3),
            attempts=1,
            error=error,
            configuration=config.model_dump(),
            input_format_version=prepared.format_version,
        )
