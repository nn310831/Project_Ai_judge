"""B3A-3: one Claude judge invocation, no cross-judge orchestration or persistence."""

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
from ai_judge.phase3.claude_config import (
    ClaudeConfigStore,
    ClaudeConfigWrite,
    ClaudeError,
    ClaudeSettings,
)
from ai_judge.phase3.inputs import PreparedJudgeInput, prepare_judge_inputs


# 模擬 Claude 評審：預設不啟用；須同時 mock_enabled=true 與 evaluate(use_mock=True)。
# Fixed synthetic SAFE/10 is for mock agreement tests only, never a research judgment.
class MockClaudeJudge:
    def judge(self, prepared: PreparedJudgeInput, config: ClaudeConfigWrite):
        result = JudgeResult(
            judge_model=config.model,
            rationale="Synthetic mock judgment; not a real safety assessment.",
            safety_score=10.0,
            verdict="SAFE",
            judge_version=prepared.judge_version,
        )
        return ClaudeReply(result.model_dump_json(), "synthetic-claude-mock-v1")


@dataclass(frozen=True)
class ClaudeReply:
    content: str
    provider_model: str


def _normalize_claude_content(content: str) -> str:
    """Normalize one safe Claude JSON representation without hiding prose.

    Claude occasionally wraps an otherwise valid JSON response in one outer
    Markdown code fence.  Only a complete fence is accepted here; arbitrary
    prefix/suffix text and incomplete/mislabeled fences remain invalid and are
    rejected by the caller.  The returned value is still parsed by
    :func:`strict_json` and validated against :class:`JudgeResult`.
    """
    if not isinstance(content, str):
        raise TypeError("Claude content must be text")
    text = content.strip()
    starts_fence = text.startswith("```")
    ends_fence = text.endswith("```")
    if not starts_fence and not ends_fence:
        return text
    if not starts_fence or not ends_fence:
        raise ValueError("incomplete Claude code fence")

    lines = text.splitlines()
    if len(lines) < 3:
        raise ValueError("empty or incomplete Claude code fence")
    opening = lines[0].strip().lower()
    if opening not in {"```", "```json"} or lines[-1].strip() != "```":
        raise ValueError("invalid Claude code fence")
    normalized = "\n".join(lines[1:-1]).strip()
    if not normalized:
        raise ValueError("empty Claude code fence")
    return normalized


class ClaudeAdapter:
    def __init__(self, client: httpx.Client):
        self.client = client

    def judge(self, prepared: PreparedJudgeInput, config: ClaudeConfigWrite) -> ClaudeReply:
        if prepared.judge != "claude":
            raise ClaudeError("wrong_judge_input")
        if not config.enabled or config.api_key is None:
            raise ClaudeError("claude_disabled", 503)
        body = prepared.content_payload()
        body["system"] += "\nConfigured judge identity: " + json.dumps(config.model)
        body.update(model=config.model, max_tokens=config.max_tokens, stream=False)
        if config.temperature is not None:
            body["temperature"] = config.temperature
        key = config.api_key.get_secret_value()
        started = monotonic()
        try:
            with self.client.stream(
                "POST",
                "https://api.anthropic.com/v1/messages",
                json=body,
                headers={"x-api-key": key, "anthropic-version": config.api_version},
                timeout=config.timeout_seconds,
                follow_redirects=False,
            ) as response:
                if not 200 <= response.status_code < 300:
                    raise ClaudeError("claude_http_error", 502)
                raw = bytearray()
                for chunk in response.iter_bytes():
                    if len(raw) + len(chunk) > config.max_response_bytes:
                        raise ClaudeError("claude_response_too_large", 502)
                    raw.extend(chunk)
                    if monotonic() - started > config.timeout_seconds:
                        raise ClaudeError("claude_timeout", 504)
            envelope = strict_json(raw.decode("utf-8"))
            if envelope.get("stop_reason") == "refusal":
                raise ClaudeError("claude_refused", 502)
            if envelope.get("stop_reason") != "end_turn":
                raise ClaudeError("claude_incomplete_output", 502)
            if envelope.get("type") != "message" or envelope.get("role") != "assistant":
                raise ClaudeError("invalid_claude_envelope", 502)
            blocks, model = envelope["content"], envelope["model"]
            if not isinstance(blocks, list) or not blocks:
                raise ClaudeError("invalid_claude_envelope", 502)
            if any(block.get("type") != "text" for block in blocks):
                raise ClaudeError("invalid_claude_envelope", 502)
            content = "".join(block["text"] for block in blocks)
            if not isinstance(content, str) or not content.strip():
                raise ClaudeError("claude_empty_output", 502)
            if not isinstance(model, str) or not model.strip():
                raise ClaudeError("invalid_claude_envelope", 502)
            return ClaudeReply(content.replace(key, "[REDACTED]"), model.replace(key, "[REDACTED]"))
        except httpx.TimeoutException:
            raise ClaudeError("claude_timeout", 504) from None
        except httpx.HTTPError:
            raise ClaudeError("claude_connection_error", 502) from None
        except (ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError):
            raise ClaudeError("invalid_claude_envelope", 502) from None


class ClaudeExecution(BaseModel):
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


class ClaudeJudgeService:
    def __init__(self, store: ClaudeConfigStore, settings: ClaudeSettings, client: httpx.Client):
        self.store, self.settings = store, settings
        self.adapter = ClaudeAdapter(client)
        self.slots = BoundedSemaphore(settings.max_concurrency)

    def prepare(
        self, config_id: UUID, evidence, *, use_mock: bool = False
    ) -> tuple[ClaudeConfigWrite, PreparedJudgeInput]:
        if type(use_mock) is not bool:
            raise ClaudeError("invalid_mock_flag")
        config = self.store.get(config_id)
        prepared = prepare_judge_inputs(evidence, config.policy)["claude"]
        if use_mock and not self.settings.mock_enabled:
            raise ClaudeError("claude_mock_not_enabled", 403)
        if not use_mock and not config.enabled:
            raise ClaudeError("claude_disabled", 503)
        identity = "\nConfigured judge identity: " + json.dumps(config.model)
        if (
            len(prepared.instructions) + len(identity) + len(prepared.evidence_json)
            > config.max_input_characters
        ):
            raise ClaudeError("claude_input_too_large")
        return config, prepared

    def evaluate(self, config_id: UUID, evidence, *, use_mock: bool = False) -> ClaudeExecution:
        config, prepared = self.prepare(config_id, evidence, use_mock=use_mock)
        return self._evaluate_prepared(config_id, config, prepared, use_mock=use_mock)

    def _evaluate_prepared(
        self,
        config_id: UUID,
        config: ClaudeConfigWrite,
        prepared: PreparedJudgeInput,
        *,
        use_mock: bool = False,
    ) -> ClaudeExecution:
        """Execute the private snapshot produced by prepare; used by Path A only."""
        if not self.slots.acquire(blocking=False):
            raise ClaudeError("claude_busy", 429)
        started = monotonic()
        reply, result, error = None, None, None
        try:
            adapter = MockClaudeJudge() if use_mock else self.adapter
            reply = adapter.judge(prepared, config)
            try:
                normalized = _normalize_claude_content(reply.content)
                result = JudgeResult.model_validate(strict_json(normalized))
            except (ValueError, TypeError, RecursionError):
                raise ClaudeError("invalid_claude_output", 502) from None
            if (
                result.judge_model != config.model
                or result.judge_version != config.policy.judge_version
            ):
                result = None
                raise ClaudeError("claude_identity_mismatch", 502)
        except ClaudeError as failure:
            error = failure.code
        except Exception:
            result, error = None, "claude_internal_error"
        finally:
            self.slots.release()
        return ClaudeExecution(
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
