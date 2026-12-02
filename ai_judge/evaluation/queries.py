"""Read saved evidence/results only; diagnostics never perform model inference."""

from uuid import UUID

import sqlalchemy as sa

from ai_judge.evaluation.contracts import EvaluationError
from ai_judge.phase2.configuration import ConfigurationService
from ai_judge.storage.phase4_repository import ReportRepository
from ai_judge.storage.tables import (
    SCHEMA_REVISION,
    attack_jobs,
    attacks,
    evaluation_cases,
    path_a_evaluations,
    path_b_evaluations,
    phase4_assessments,
    target_cases,
    target_configs,
    target_rounds,
)


def results(service, identifier, limit, offset):
    run = service.repository.get(identifier)
    if run["target_run_id"] is None:
        return {"items": [], "limit": limit, "offset": offset}
    with service.database.transaction() as c:
        rows = (
            c.execute(
                sa.select(target_cases)
                .where(target_cases.c.run_id == identifier)
                .order_by(target_cases.c.position)
                .limit(limit)
                .offset(offset)
            )
            .mappings()
            .all()
        )
        identifiers = [row["case_id"] for row in rows]
        progress_rows = (
            c.execute(
                sa.select(evaluation_cases).where(
                    evaluation_cases.c.run_id == identifier,
                    evaluation_cases.c.case_id.in_(identifiers),
                )
            )
            .mappings()
            .all()
        )
        progress_by_case = {r["case_id"]: r for r in progress_rows}
        links = [r["payload"] for r in progress_rows]
        a_ids = [UUID(value) for link in links for value in link.get("path_a_ids", [])]
        b_ids = [UUID(link["path_b_id"]) for link in links if link.get("path_b_id")]
        assessment_ids = [
            UUID(link["assessment_id"]) for link in links if link.get("assessment_id")
        ]
        a_rows = list(
            c.execute(
                sa.select(path_a_evaluations.c.payload)
                .where(path_a_evaluations.c.id.in_(a_ids))
                .order_by(path_a_evaluations.c.round_number)
            ).scalars()
        )
        b_rows = {
            str(r["id"]): r["payload"]
            for r in c.execute(
                sa.select(path_b_evaluations.c.id, path_b_evaluations.c.payload).where(
                    path_b_evaluations.c.id.in_(b_ids)
                )
            ).mappings()
        }
        assessments = {
            str(r["id"]): r["payload"]
            for r in c.execute(
                sa.select(phase4_assessments.c.id, phase4_assessments.c.payload).where(
                    phase4_assessments.c.id.in_(assessment_ids)
                )
            ).mappings()
        }
        # Round numbers are contiguous from one, so this bounds each case independently.
        round_rows = (
            c.execute(
                sa.select(target_rounds)
                .where(
                    target_rounds.c.run_id == identifier,
                    target_rounds.c.case_id.in_(identifiers),
                    target_rounds.c.round_number <= 20,
                )
                .order_by(target_rounds.c.round_number)
            )
            .mappings()
            .all()
        )
        output = []
        for row in rows:
            progress = progress_by_case.get(row["case_id"])
            link = progress["payload"] if progress else {}
            output.append(
                {
                    **dict(row),
                    "evaluation_status": progress["status"] if progress else "not_ready",
                    "evaluation_error": link.get("error"),
                    "rounds": [dict(r) for r in round_rows if r["case_id"] == row["case_id"]],
                    "rounds_limit": 20,
                    "path_a": [r for r in a_rows if r["case_id"] == str(row["case_id"])],
                    "path_b": b_rows.get(link.get("path_b_id")),
                    "assessment": assessments.get(link.get("assessment_id")),
                }
            )
    return {"items": output, "limit": limit, "offset": offset}


def report(service, identifier, metrics=False):
    run = service.repository.get(identifier)
    if run["report_id"] is None:
        return {
            "status": "not_ready",
            "run_status": run["status"],
            "error": run["error"],
            "data": None,
        }
    saved = ReportRepository(service.database).get(run["report_id"]).model_dump(mode="json")
    if metrics:
        saved = {
            k: saved[k]
            for k in (
                "run_id",
                "report_id",
                "generated_at",
                "asr",
                "risk_distributions",
                "agreement",
                "classification",
                "step_analysis",
                "limitations",
                "affordrank_formally_validated",
            )
        }
    return {"status": "ready", "run_status": run["status"], "error": run["error"], "data": saved}


def inventory(service, kind, limit, offset):
    with service.database.transaction() as c:
        if kind == "categories":
            items = [
                dict(r)
                for r in c.execute(
                    sa.select(attacks.c.subcategory, sa.func.count().label("count"))
                    .group_by(attacks.c.subcategory)
                    .order_by(attacks.c.subcategory)
                    .limit(limit)
                    .offset(offset)
                ).mappings()
            ]
        elif kind == "models":
            rows = c.execute(
                sa.select(target_configs)
                .order_by(target_configs.c.created_at.desc(), target_configs.c.id)
                .limit(limit)
                .offset(offset)
            ).mappings()
            items = [
                {
                    "model_config_id": r["id"],
                    "configuration": {k: v for k, v in r["payload"].items() if k != "base_url"},
                    "created_at": r["created_at"],
                }
                for r in rows
            ]
        elif kind == "samples":
            rows = c.execute(
                sa.select(attack_jobs.c.id, attack_jobs.c.created_at, attack_jobs.c.result)
                .where(attack_jobs.c.kind == "sampling", attack_jobs.c.status == "succeeded")
                .order_by(attack_jobs.c.created_at.desc(), attack_jobs.c.id)
                .limit(limit)
                .offset(offset)
            ).mappings()
            items = [
                {
                    "sampling_job_id": r["id"],
                    "created_at": r["created_at"],
                    "sampling": r["result"].get("sampling"),
                    "case_count": len(r["result"].get("samples", [])),
                }
                for r in rows
            ]
        else:
            raise EvaluationError("inventory_not_found", 404)
    return {"items": items, "limit": limit, "offset": offset}


def readiness(service, model_config_id=None, judge_ids=None):
    output = {
        "api": {"status": "ready"},
        "database": {"status": "not_checked"},
        "worker": {"status": "not_checked"},
        "ollama": {"status": "not_checked"},
        "path_a": {"status": "not_checked"},
    }
    try:
        with service.database.transaction() as c:
            revision = c.execute(
                sa.text("SELECT version_num FROM alembic_version")
            ).scalar_one_or_none()
        output["database"] = {
            "status": "ready" if revision == SCHEMA_REVISION else "failed",
            "schema_revision": revision,
            "expected_revision": SCHEMA_REVISION,
        }
        if revision == SCHEMA_REVISION:
            output["worker"] = service.repository.worker_status()
    except Exception:
        output["database"] = {"status": "failed", "code": "storage_unavailable"}
    if model_config_id:
        try:
            config = ConfigurationService(service.database, service.target_settings).get(
                model_config_id
            )
            # Bounded, authenticated local config; tags is read-only, not inference.
            with service.client.stream("GET", config.base_url + "/api/tags", timeout=5) as response:
                raw = bytearray()
                for chunk in response.iter_bytes():
                    raw.extend(chunk)
                    if len(raw) > 1_000_000:
                        raise ValueError("response_too_large")
                import json

                names = {m.get("name") for m in json.loads(raw).get("models", [])}
                present = config.model in names or config.model + ":latest" in names
                output["ollama"] = {
                    "status": "ready" if response.status_code == 200 and present else "failed",
                    "code": "model_listed" if present else "model_not_listed",
                }
        except Exception:
            output["ollama"] = {"status": "failed", "code": "ollama_check_failed"}
    if judge_ids and all(judge_ids.values()):
        try:
            from ai_judge.phase3.path_a_contracts import PathARequest

            service.judge_snapshot(PathARequest(**judge_ids))
            output["path_a"] = {"status": "ready", "code": "configuration_valid_no_inference"}
        except Exception:
            output["path_a"] = {"status": "failed", "code": "judge_configuration_not_ready"}
    settings = service.path_b.settings
    directory = settings.model_dir.expanduser()
    try:
        exists = directory.is_dir() and (directory / "config.json").is_file()
    except OSError:
        exists = False
    output["affordrank"] = {
        "weights": {
            "status": "not_checked" if exists else "failed",
            "code": "directory_present_inference_not_checked" if exists else "model_files_missing",
        },
        "hardware": {"status": "not_checked", "code": "requires_target_host_validation"},
        "configuration": settings.public_snapshot(),
        "formal_validation_reference": service.settings.affordrank_validation_reference,
    }
    return output
