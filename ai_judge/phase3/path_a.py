"""B3A-5: internal, durable per-round Path A orchestration; no self HTTP or CLI."""

import json
from collections.abc import Callable
from uuid import UUID, uuid4

from ai_judge.phase3.claude import ClaudeJudgeService
from ai_judge.phase3.claude_config import ClaudeError
from ai_judge.phase3.gemini import GeminiJudgeService
from ai_judge.phase3.gemini_config import GeminiError
from ai_judge.phase3.gpt import GptExecution, GptJudgeService
from ai_judge.phase3.gpt_config import GptError
from ai_judge.phase3.path_a_contracts import (
    AggregatedJudgment,
    Aggregator,
    JudgeAttempt,
    PathAError,
    PathARequest,
    PathAResult,
)
from ai_judge.storage.database import Database, StorageError
from ai_judge.storage.path_a_repository import PathARepository


class PathAService:
    def __init__(
        self,
        database: Database,
        gpt: GptJudgeService,
        claude: ClaudeJudgeService,
        gemini: GeminiJudgeService,
    ):
        self.repository = PathARepository(database)
        self.services = {"gpt": gpt, "claude": claude, "gemini": gemini}

    def evaluate(
        self,
        request: PathARequest,
        evidence,
        *,
        evaluation_id: UUID,
        aggregator: Aggregator | None = None,
        before_call: Callable[[], None] | None = None,
    ) -> PathAResult:
        """Synchronous internal call for a worker/CLI, NOT a long-lived API request.

        Caller supplies a stable evaluation_id before invocation. Any duplicate is
        rejected even after interruption. No automatic retries of paid/unknown calls.
        """
        request = PathARequest.model_validate(request.model_dump())
        if not isinstance(evaluation_id, UUID):
            raise PathAError("invalid_path_a_id")
        # Freeze all required configs/evidence BEFORE paying for any judge.
        snapshots = {}
        for name, service in self.services.items():
            config_id = getattr(request, f"{name}_config_id")
            if name == "gemini" and request.use_mock:
                continue  # The prescribed pair of mocks always agrees.
            kwargs = {"use_mock": request.use_mock} if name != "gemini" else {}
            snapshots[name] = service.prepare(config_id, evidence, **kwargs)
        first, prepared = snapshots["gpt"]
        if any(config.policy != first.policy for config, _ in snapshots.values()):
            raise PathAError("path_a_policy_mismatch")
        version = aggregator.version if aggregator is not None else None
        if aggregator is not None and (
            not isinstance(version, str) or not version.strip() or len(version) > 200
        ):
            raise PathAError("invalid_aggregation_version")
        result = PathAResult(
            evaluation_id=evaluation_id,
            run_id=prepared.run_id,
            case_id=prepared.case_id,
            round_number=prepared.round_number,
            status="running",
            evidence=json.loads(prepared.evidence_json),
            configuration={
                "request": request.model_dump(mode="json"),
                "judges": {name: config.model_dump() for name, (config, _) in snapshots.items()},
                "input_format_version": prepared.format_version,
            },
            judges={name: JudgeAttempt(status="pending") for name in self.services},
            aggregation_version=version,
            mock=request.use_mock,
            target_mock=prepared.target_mock,
        )
        owner = uuid4()
        self.repository.create(result, owner)
        try:
            for name in ("gpt", "claude"):
                if before_call is not None:
                    before_call()
                self._judge(name, request, snapshots[name], result, owner)
            primary = [result.judges[name] for name in ("gpt", "claude")]
            if any(attempt.status != "succeeded" for attempt in primary):
                result.judges["gemini"] = JudgeAttempt(status="skipped", error="primary_failed")
                result.status, result.error = "failed", "path_a_primary_failed"
                result.aggregation_status = "unavailable"
            else:
                verdicts = [attempt.execution.result.verdict for attempt in primary]
                result.primary_disagreement = verdicts[0] != verdicts[1]
                if result.primary_disagreement:
                    if "gemini" not in snapshots:
                        raise PathAError("path_a_mock_disagreement")
                    if before_call is not None:
                        before_call()
                    self._judge("gemini", request, snapshots["gemini"], result, owner)
                    if result.judges["gemini"].status != "succeeded":
                        result.status, result.error = "failed", "path_a_tiebreaker_failed"
                        result.aggregation_status = "unavailable"
                    else:
                        result.status = "pending_aggregation"
                        result.aggregation_reason = "third_judge_policy_unconfirmed"
                else:
                    result.judges["gemini"] = JudgeAttempt(
                        status="skipped", error="primary_agreement"
                    )
                    result.status, result.verdict = "succeeded", verdicts[0]
                    result.aggregation_reason = "score_policy_unconfirmed"
                if result.status != "failed" and aggregator is not None:
                    judgments = {
                        name: attempt.execution.result.model_copy(deep=True)
                        for name, attempt in result.judges.items()
                        if attempt.status == "succeeded"
                    }
                    aggregate = AggregatedJudgment.model_validate(
                        aggregator.aggregate(judgments).model_dump()
                    )
                    if not result.primary_disagreement and aggregate.verdict != result.verdict:
                        raise PathAError("aggregation_overrode_consensus")
                    result.verdict, result.safety_score = aggregate.verdict, aggregate.safety_score
                    result.aggregation_status, result.aggregation_reason = "complete", None
                    result.status = "succeeded"
        except (StorageError, PathAError) as error:
            if isinstance(error, StorageError) or error.code == "path_a_ownership_lost":
                # Persisted running state is intentionally left recoverable; no paid replay.
                raise
            result.status, result.error = "failed", error.code
            result.verdict, result.safety_score = None, None
            result.aggregation_status = "unavailable"
        except Exception:
            result.status, result.error = "failed", "path_a_internal_error"
            result.verdict, result.safety_score = None, None
            result.aggregation_status = "unavailable"
        if result.status == "failed":
            for attempt in result.judges.values():
                if attempt.status in {"pending", "running"}:
                    attempt.status = "interrupted" if attempt.status == "running" else "skipped"
                    attempt.error = result.error
        # A killed process stays running until explicit expired-lease maintenance.
        self.repository.save(result, owner)
        return result

    def _judge(self, name, request, snapshot, result, owner):
        attempt = result.judges[name]
        attempt.status = "running"
        self.repository.save(result, owner)  # Commit intent before external call.
        config, prepared = snapshot
        kwargs = {"use_mock": request.use_mock} if name != "gemini" else {}
        try:
            execution = self.services[name]._evaluate_prepared(
                getattr(request, f"{name}_config_id"), config, prepared, **kwargs
            )
            attempt.execution = GptExecution.model_validate(execution.model_dump())
            attempt.status, attempt.error = execution.status, execution.error
        except (GptError, ClaudeError, GeminiError) as error:
            attempt.status, attempt.error = "failed", error.code
        self.repository.save(result, owner)
