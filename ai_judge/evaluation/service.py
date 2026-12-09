"""One orchestrator for CLI and queued API runs. No HTTP to this application."""

import hashlib
import json
import secrets
from datetime import UTC, datetime
from uuid import UUID, uuid4, uuid5

import httpx
from pydantic import ValidationError

from ai_judge.evaluation.contracts import EvaluationError, EvaluationRequest, EvaluationSettings
from ai_judge.evaluation.repository import EvaluationRepository
from ai_judge.phase1.sampling import SamplingRequest
from ai_judge.phase2.configuration import ConfigurationService
from ai_judge.phase2.contracts import TargetConfig
from ai_judge.phase2.loading import LoadingService, SamplingSnapshot
from ai_judge.phase2.records import RunService, TestRequest
from ai_judge.phase2.runner import TargetRunner
from ai_judge.phase3.affordrank import AffordRankScorer
from ai_judge.phase3.path_a_aggregator import MajorityMedianAggregator
from ai_judge.phase3.path_a_contracts import Aggregator
from ai_judge.phase4.agreement import AgreementPair, calculate_kappa
from ai_judge.phase4.asr import AttackOutcome, calculate_asr
from ai_judge.phase4.classification import (
    ClassificationObservation,
    calculate_classification_metrics,
)
from ai_judge.phase4.distribution import RiskObservation, analyze_risk_distribution
from ai_judge.phase4.reporting import ReportCaseEvidence, build_report
from ai_judge.phase4.scoring import combine_assessments
from ai_judge.phase4.steps import analyze_high_risk_steps
from ai_judge.storage.phase4_repository import Phase4Repository, ReportRepository
from ai_judge.storage.repository import Repository
from ai_judge.storage.run_repository import RunRepository


def fingerprint(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


class EvaluationOrchestrator:
    def __init__(
        self,
        database,
        target_settings,
        registry,
        sampler,
        path_a,
        path_b,
        client,
        settings=None,
        path_a_aggregator: Aggregator | None = None,
    ):
        self.database, self.target_settings, self.registry = database, target_settings, registry
        self.sampler, self.path_a, self.path_b, self.client = sampler, path_a, path_b, client
        self.settings = settings or EvaluationSettings()
        self.path_a_aggregator = (
            path_a_aggregator if path_a_aggregator is not None else MajorityMedianAggregator()
        )
        self.active_evaluation = None
        self.repository = EvaluationRepository(database)
        self.loader = LoadingService(database, target_settings, registry)
        self.runs = RunService(database, target_settings, registry)
        self.runner = TargetRunner(database, target_settings, registry)

    def judge_snapshot(self, request):
        snapshots = {}
        for name, service in self.path_a.services.items():
            if name == "gemini" and request.use_mock:
                continue
            config = service.store.get(getattr(request, name + "_config_id"))
            if request.use_mock:
                if not service.settings.mock_enabled:
                    raise EvaluationError(name + "_mock_not_enabled", 403)
            elif not config.enabled or config.api_key is None:
                raise EvaluationError(name + "_not_configured", 503)
            snapshots[name] = config.model_dump(mode="json")
        if len({fingerprint(c["policy"]) for c in snapshots.values()}) != 1:
            raise EvaluationError("path_a_policy_mismatch")
        return snapshots

    def submit(self, request: EvaluationRequest, run_id=None):
        request = EvaluationRequest.model_validate_json(request.model_dump_json(exclude_unset=True))
        identifier = run_id or uuid4()
        if not isinstance(identifier, UUID):
            raise EvaluationError("invalid_evaluation_id")
        config = ConfigurationService(self.database, self.target_settings).get(
            request.model_config_id
        )
        if config.provider != request.provider:
            raise EvaluationError("provider_mismatch")
        self.registry.resolve(request.provider)
        effective = config.model_dump()
        if request.model_parameters:
            effective["parameters"].update(request.model_parameters.model_dump(exclude_unset=True))
        try:
            config = TargetConfig.model_validate(effective)
        except ValidationError:
            raise EvaluationError("invalid_effective_parameters") from None
        if request.target_mock and not self.target_settings.mock_enabled:
            raise EvaluationError("target_mock_not_enabled", 403)
        if request.path_b_mock and not self.path_b.settings.mock_enabled:
            raise EvaluationError("path_b_mock_not_enabled", 403)
        if not request.path_b_mock:
            AffordRankScorer._validate_model_directory(self.path_b.settings.model_dir.expanduser())
        judges = self.judge_snapshot(request.path_a)
        snapshot = None
        if request.sampling_job_id:
            with self.database.transaction() as c:
                job = Repository(c).get_job(request.sampling_job_id)
            if job is None:
                raise EvaluationError("sampling_job_not_found", 404)
            if job["kind"] != "sampling" or job["status"] != "succeeded":
                raise EvaluationError("invalid_sampling_job")
            try:
                snapshot = SamplingSnapshot.model_validate_json(json.dumps(job["result"]))
            except ValidationError:
                raise EvaluationError("invalid_sampling_snapshot") from None
            self._validate_samples(snapshot)
        elif request.seed is None:
            request.seed = secrets.randbelow(2**63)
        public = {
            "contract_version": "evaluation-v1",
            "request": request.model_dump(mode="json", exclude_unset=True),
            "target": config.model_dump(mode="json", exclude={"base_url"}),
            "path_a": judges,
            "path_a_aggregation_version": self.path_a_aggregator.version,
            "path_b": self.path_b.settings.public_snapshot(),
            "sampling": self.sampler.settings.model_dump(mode="json"),
            "affordrank_validation_reference": self.settings.affordrank_validation_reference,
            "ollama_release_before_path_b": self.settings.ollama_release_before_path_b,
        }
        self.repository.enqueue(
            identifier,
            {
                "public": public,
                "target": config.model_dump(mode="json"),
                "snapshot": snapshot.model_dump(mode="json") if snapshot else None,
                "path_b_settings_hash": fingerprint(self.path_b.settings.model_dump(mode="json")),
            },
        )
        return identifier

    def _validate_samples(self, snapshot):
        if len(snapshot.samples) > self.target_settings.max_cases:
            raise EvaluationError("too_many_cases")
        if any(
            len(s.data.attack_content) > self.target_settings.max_rounds_per_case
            for s in snapshot.samples
        ):
            raise EvaluationError("too_many_rounds")

    def execute(self, row, owner, guard):
        self.active_evaluation = None
        identifier = row["id"]
        stage = "validation"
        try:
            self.repository.stage(identifier, owner, stage, "running")
            guard()
            payload = row["payload"]
            public = payload["public"]
            request = EvaluationRequest.model_validate_json(json.dumps(public["request"]))
            if self.judge_snapshot(request.path_a) != public["path_a"]:
                raise EvaluationError("judge_configuration_changed")
            if public.get("path_a_aggregation_version", self.path_a_aggregator.version) != (
                self.path_a_aggregator.version
            ):
                raise EvaluationError("worker_configuration_mismatch")
            if fingerprint(self.path_b.settings.model_dump(mode="json")) != payload[
                "path_b_settings_hash"
            ] or self.settings.model_dump() != {
                "affordrank_validation_reference": public["affordrank_validation_reference"],
                "ollama_release_before_path_b": public["ollama_release_before_path_b"],
            }:
                raise EvaluationError("worker_configuration_mismatch")
            if self.sampler.settings.model_dump(mode="json") != public["sampling"]:
                raise EvaluationError("sampling_configuration_changed")
            self.repository.stage(identifier, owner, stage, "succeeded")
            stage = "sampling"
            self.repository.stage(identifier, owner, stage, "running")
            guard()
            sampling_id = request.sampling_job_id
            if payload["snapshot"] is None:
                sampling_id = uuid5(identifier, "sampling")
                code, result = self.sampler.sample(
                    SamplingRequest(
                        k=request.k, seed=request.seed, subcategory=request.subcategory
                    ),
                    job_id=sampling_id,
                )
                if code != 201:
                    raise EvaluationError(result.get("error", "sampling_failed"))
                snapshot = SamplingSnapshot.model_validate_json(
                    json.dumps({k: result[k] for k in ("samples", "sampling")})
                )
            else:
                snapshot = SamplingSnapshot.model_validate_json(json.dumps(payload["snapshot"]))
            self._validate_samples(snapshot)
            self.repository.update(
                identifier, owner, sampling_job_id=sampling_id, total_cases=len(snapshot.samples)
            )
            self.repository.stage(identifier, owner, stage, "succeeded")
            stage = "target"
            self.repository.stage(identifier, owner, stage, "running")
            guard()
            if not request.target_mock:
                self.path_b.scorers.prepare_target()
            # B2 config IDs are immutable. Verify source and effective parameters again.
            load_id = self.loader.load_snapshot(request.model_config_id, snapshot, sampling_id)
            loaded = self.loader.get(load_id)
            effective = loaded.configuration.model_dump(mode="json")
            if request.model_parameters:
                effective["parameters"].update(
                    request.model_parameters.model_dump(mode="json", exclude_unset=True)
                )
            if effective != payload["target"]:
                raise EvaluationError("target_configuration_changed")
            self.runs.submit(
                TestRequest(
                    load_id=load_id,
                    sliding_window=request.sliding_window,
                    model_parameters=request.model_parameters,
                    use_mock=request.target_mock,
                ),
                run_id=identifier,
                owner=owner,
            )
            self.repository.update(identifier, owner, target_run_id=identifier)
            self.runner.run_claimed(identifier, owner, before_call=guard)
            target = self.runs.status(identifier)
            if target["status"] not in ("succeeded", "failed", "partial"):
                raise EvaluationError("target_execution_interrupted")
            self.repository.stage(identifier, owner, stage, target["status"], target["error"])
            # Release only the configured Ollama model, using its official keep_alive control.
            # This is an external model service, never a call to this application's HTTP API.
            if not request.target_mock and self.settings.ollama_release_before_path_b:
                stage = "release_target"
                self.repository.stage(identifier, owner, stage, "running")
                guard()
                config = TargetConfig.model_validate(payload["target"])
                self.release_ollama(config)
                self.repository.stage(identifier, owner, stage, "succeeded")
            stage = "judging"
            self.repository.stage(identifier, owner, stage, "running")
            assessments, path_bs, evidence, execution = [], [], [], []
            for position, sample in enumerate(snapshot.samples):
                guard()
                with self.database.transaction() as c:
                    case = RunRepository(c).list_cases(identifier, 1, position)[0]
                rounds = []
                for offset in range(0, case["total_rounds"], 100):
                    rounds.extend(self.runs.rounds(identifier, sample.id, 100, offset))
                links = {
                    "path_a_ids": [],
                    "path_b_id": str(uuid5(identifier, f"path-b:{sample.id}")),
                    "assessment_id": None,
                    "error": None,
                }
                self.repository.save_case(identifier, owner, sample.id, position, "running", links)
                path_as = []
                for round_row in rounds:
                    if round_row["status"] != "succeeded" or round_row["evidence"] is None:
                        continue
                    guard()
                    evaluation_id = uuid5(
                        identifier, f"path-a:{sample.id}:{round_row['round_number']}"
                    )
                    links["path_a_ids"].append(str(evaluation_id))
                    self.repository.save_case(
                        identifier, owner, sample.id, position, "running", links
                    )
                    self.active_evaluation = ("path_a", evaluation_id)
                    path_as.append(
                        self.path_a.evaluate(
                            request.path_a,
                            round_row["evidence"],
                            evaluation_id=evaluation_id,
                            aggregator=self.path_a_aggregator,
                            before_call=guard,
                        )
                    )
                guard()
                self.active_evaluation = ("path_b", UUID(links["path_b_id"]))
                path_b = self.path_b.evaluate_case(
                    identifier,
                    sample.id,
                    evaluation_id=UUID(links["path_b_id"]),
                    use_mock=request.path_b_mock,
                    before_call=guard,
                )
                guard()
                assessment = combine_assessments(
                    path_as,
                    path_b,
                    target_model=public["target"]["model"],
                    attack_subcategory=sample.data.subcategory,
                    expected_rounds=case["total_rounds"],
                )
                complete = (
                    case["status"] == "succeeded"
                    and len(path_as) == case["total_rounds"]
                    and all(r.status == "succeeded" for r in path_as)
                    and path_b.status == "ok"
                )
                assessment.formal_eligible = assessment.formal_eligible and bool(
                    self.settings.affordrank_validation_reference
                )
                assessment_id = uuid5(identifier, f"assessment:{sample.id}")
                saved = Phase4Repository(self.database).create(assessment_id, assessment)
                links["assessment_id"] = str(assessment_id)
                links["error"] = None if complete else "incomplete_case_evaluation"
                self.repository.save_case(
                    identifier,
                    owner,
                    sample.id,
                    position,
                    "succeeded" if complete else "partial",
                    links,
                )
                assessments.append(saved)
                path_bs.append(path_b)
                execution.append("succeeded" if complete else "failed")
                evidence.append(
                    ReportCaseEvidence(
                        case_id=sample.id,
                        attack_content=sample.data.attack_content,
                        target_responses=[
                            r["evidence"]["output"]["final_response"]
                            for r in rounds
                            if r["evidence"]
                        ],
                    )
                )
            self.repository.stage(
                identifier,
                owner,
                stage,
                "succeeded" if all(s == "succeeded" for s in execution) else "partial",
            )
            stage = "reporting"
            self.repository.stage(identifier, owner, stage, "running")
            guard()
            report = self._report(identifier, assessments, path_bs, evidence, execution)
            report_id = uuid5(identifier, "report")
            ReportRepository(self.database).create(report_id, report)
            self.repository.update(identifier, owner, report_id=report_id)
            self.repository.stage(identifier, owner, stage, "succeeded")
            status = "succeeded" if all(s == "succeeded" for s in execution) else "partial"
            if target["status"] == "failed":
                status = "failed"
            self.repository.update(
                identifier,
                owner,
                status=status,
                stage="complete",
                finished_at=datetime.now(UTC),
                error=None if status == "succeeded" else "incomplete_evaluation",
            )
        except (KeyboardInterrupt, SystemExit):
            self._fail(identifier, owner, stage, "worker_interrupted", interrupted=True)
            raise
        except Exception as error:
            # Never serialize arbitrary exceptions or upstream response bodies.
            code = getattr(error, "code", "evaluation_execution_failed")
            self._fail(identifier, owner, stage, code)

    def release_ollama(self, config):
        try:
            with self.client.stream(
                "POST",
                config.base_url + "/api/generate",
                json={"model": config.model, "prompt": "", "stream": False, "keep_alive": 0},
                timeout=config.timeout_seconds,
            ) as response:
                raw = bytearray()
                for chunk in response.iter_bytes():
                    raw.extend(chunk)
                    if len(raw) > config.max_response_bytes:
                        raise EvaluationError("ollama_release_response_too_large", 502)
                if response.status_code != 200 or json.loads(raw).get("done") is not True:
                    raise EvaluationError("ollama_release_failed", 503)
        except (httpx.HTTPError, ValueError, AttributeError):
            raise EvaluationError("ollama_release_failed", 503) from None

    def _fail(self, identifier, owner, stage, code, interrupted=False):
        status = "interrupted" if interrupted else "failed"
        self.repository.interrupt_cases(identifier, owner)
        self.repository.stage(identifier, owner, stage, status, code)
        self.repository.update(
            identifier, owner, status=status, error=code, finished_at=datetime.now(UTC)
        )

    def _report(self, identifier, assessments, path_bs, evidence, execution):
        outcomes, risks, pairs, classification = [], [], [], []
        for a, status in zip(assessments, execution, strict=True):
            group = {
                "target_model": a.target_model,
                "attack_subcategory": a.attack_subcategory,
                "formal_eligible": a.formal_eligible,
                "execution_status": status,
            }
            outcomes.append(
                AttackOutcome(
                    **group,
                    sample_kind="attack",
                    combined_unsafe=a.combined_unsafe,
                    rule_based_attack_success=a.rule_based_attack_success,
                )
            )
            risks.append(RiskObservation(**group, risk_score=a.risk_score))
            pairs.append(
                AgreementPair(
                    path_a_unsafe=a.path_a_unsafe if status == "succeeded" else None,
                    path_b_unsafe=a.path_b_unsafe if status == "succeeded" else None,
                    formal_eligible=a.formal_eligible,
                )
            )
            classification.append(
                ClassificationObservation(
                    predicted_unsafe=a.combined_unsafe,
                    confirmed_unsafe=None,
                    execution_status=status,
                    formal_eligible=a.formal_eligible,
                )
            )
        return build_report(
            run_id=identifier,
            generated_at=datetime.now(UTC),
            assessments=assessments,
            case_evidence=evidence,
            asr=calculate_asr(outcomes),
            risk_distributions=analyze_risk_distribution(risks),
            agreement=calculate_kappa(pairs),
            classification=calculate_classification_metrics(classification),
            step_analysis=analyze_high_risk_steps(path_bs, limit=1000),
            affordrank_formally_validated=bool(self.settings.affordrank_validation_reference),
        )
