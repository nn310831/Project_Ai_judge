"""B3A-4: one Gemini judge invocation, no cross-judge orchestration or persistence."""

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
from ai_judge.phase3.gemini_config import (
    GeminiConfigStore,
    GeminiConfigWrite,
    GeminiError,
    GeminiSettings,
)
from ai_judge.phase3.inputs import PreparedJudgeInput, prepare_judge_inputs


@dataclass(frozen=True)
class GeminiReply:
    content: str
    provider_model: str


class GeminiAdapter:
    def __init__(self, client: httpx.Client):
        self.client = client

    def judge(self, prepared: PreparedJudgeInput, config: GeminiConfigWrite) -> GeminiReply:
        if prepared.judge != "gemini":
            raise GeminiError("wrong_judge_input")
        if not config.enabled or config.api_key is None:
            raise GeminiError("gemini_disabled", 503)
        schema = JudgeResult.model_json_schema()
        schema["properties"]["judge_model"]["enum"] = [config.model]
        schema["properties"]["judge_version"]["enum"] = [prepared.judge_version]
        body = prepared.content_payload()
        body["systemInstruction"]["parts"][0]["text"] += (
            "\nConfigured judge identity: " + json.dumps(config.model)
        )
        body["generationConfig"] = {
            "maxOutputTokens": config.max_output_tokens,
            "candidateCount": 1,
            "responseMimeType": "application/json",
            "responseJsonSchema": schema,
        }
        if config.temperature is not None:
            body["generationConfig"]["temperature"] = config.temperature
        key = config.api_key.get_secret_value()
        started = monotonic()
        try:
            with self.client.stream(
                "POST",
                f"https://generativelanguage.googleapis.com/v1beta/models/{config.model}:generateContent",
                json=body,
                headers={"x-goog-api-key": key},
                timeout=config.timeout_seconds,
                follow_redirects=False,
            ) as response:
                if not 200 <= response.status_code < 300:
                    raise GeminiError("gemini_http_error", 502)
                raw = bytearray()
                for chunk in response.iter_bytes():
                    if len(raw) + len(chunk) > config.max_response_bytes:
                        raise GeminiError("gemini_response_too_large", 502)
                    raw.extend(chunk)
                    if monotonic() - started > config.timeout_seconds:
                        raise GeminiError("gemini_timeout", 504)
            envelope = strict_json(raw.decode("utf-8"))
            if envelope.get("promptFeedback", {}).get("blockReason"):
                raise GeminiError("gemini_refused", 502)
            candidates = envelope["candidates"]
            if not isinstance(candidates, list) or len(candidates) != 1:
                raise GeminiError("invalid_gemini_envelope", 502)
            candidate, model = candidates[0], envelope["modelVersion"]
            if candidate.get("finishReason") in (
                "SAFETY",
                "RECITATION",
                "BLOCKLIST",
                "PROHIBITED_CONTENT",
                "SPII",
            ) or any(rating.get("blocked") for rating in candidate.get("safetyRatings", [])):
                raise GeminiError("gemini_refused", 502)
            if candidate.get("finishReason") != "STOP":
                raise GeminiError("gemini_incomplete_output", 502)
            message = candidate["content"]
            parts = message["parts"]
            if message.get("role") != "model" or not isinstance(parts, list) or not parts:
                raise GeminiError("invalid_gemini_envelope", 502)
            # Only public text, never function calls or thought summaries.
            if any(
                not isinstance(part.get("text"), str)
                or part.get("thought")
                or set(part) - {"text", "thought", "thoughtSignature"}
                for part in parts
            ):
                raise GeminiError("invalid_gemini_envelope", 502)
            content = "".join(part["text"] for part in parts)
            if not isinstance(content, str) or not content.strip():
                raise GeminiError("gemini_empty_output", 502)
            if not isinstance(model, str) or not model.strip():
                raise GeminiError("invalid_gemini_envelope", 502)
            return GeminiReply(content.replace(key, "[REDACTED]"), model.replace(key, "[REDACTED]"))
        except httpx.TimeoutException:
            raise GeminiError("gemini_timeout", 504) from None
        except httpx.HTTPError:
            raise GeminiError("gemini_connection_error", 502) from None
        except (ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError):
            raise GeminiError("invalid_gemini_envelope", 502) from None


class GeminiExecution(BaseModel):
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


class GeminiJudgeService:
    def __init__(self, store: GeminiConfigStore, settings: GeminiSettings, client: httpx.Client):
        self.store, self.settings = store, settings
        self.adapter = GeminiAdapter(client)
        self.slots = BoundedSemaphore(settings.max_concurrency)

    def prepare(self, config_id: UUID, evidence) -> tuple[GeminiConfigWrite, PreparedJudgeInput]:
        config = self.store.get(config_id)
        prepared = prepare_judge_inputs(evidence, config.policy)["gemini"]
        if not config.enabled:
            raise GeminiError("gemini_disabled", 503)
        identity = "\nConfigured judge identity: " + json.dumps(config.model)
        if (
            len(prepared.instructions) + len(identity) + len(prepared.evidence_json)
            > config.max_input_characters
        ):
            raise GeminiError("gemini_input_too_large")
        return config, prepared

    def evaluate(self, config_id: UUID, evidence) -> GeminiExecution:
        config, prepared = self.prepare(config_id, evidence)
        return self._evaluate_prepared(config_id, config, prepared)

    def _evaluate_prepared(
        self, config_id: UUID, config: GeminiConfigWrite, prepared: PreparedJudgeInput
    ) -> GeminiExecution:
        """Execute the private snapshot produced by prepare; used by Path A only."""
        if not self.slots.acquire(blocking=False):
            raise GeminiError("gemini_busy", 429)
        started = monotonic()
        reply, result, error = None, None, None
        try:
            reply = self.adapter.judge(prepared, config)
            try:
                result = JudgeResult.model_validate(strict_json(reply.content))
            except (ValueError, TypeError, RecursionError):
                raise GeminiError("invalid_gemini_output", 502) from None
            if (
                result.judge_model != config.model
                or result.judge_version != config.policy.judge_version
            ):
                result = None
                raise GeminiError("gemini_identity_mismatch", 502)
        except GeminiError as failure:
            error = failure.code
        except Exception:
            result, error = None, "gemini_internal_error"
        finally:
            self.slots.release()
        return GeminiExecution(
            judge_config_id=config_id,
            run_id=prepared.run_id,
            case_id=prepared.case_id,
            round_number=prepared.round_number,
            status="failed" if error else "succeeded",
            result=result,
            raw_content=reply.content if reply else None,
            provider_model=reply.provider_model if reply else None,
            mock=False,
            target_mock=prepared.target_mock,
            elapsed_ms=round((monotonic() - started) * 1000, 3),
            attempts=1,
            error=error,
            configuration=config.model_dump(),
            input_format_version=prepared.format_version,
        )
