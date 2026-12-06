"""Read and manage saved catalog/evidence records; never perform inference."""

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
    evaluation_runs,
    path_a_evaluations,
    path_b_evaluations,
    phase4_assessments,
    target_cases,
    target_configs,
    target_loads,
    target_rounds,
)


def results(
    service,
    identifier,
    limit,
    offset,
    *,
    case_id=None,
    subcategory=None,
    path_a_verdict=None,
    path_b_verdict=None,
    combined_verdict=None,
    has_error=None,
    risk_min=None,
    risk_max=None,
    sort="position",
):
    if risk_min is not None and risk_max is not None and risk_min > risk_max:
        raise EvaluationError("invalid_risk_range")
    run = service.repository.get(identifier)
    if run["target_run_id"] is None:
        return {"items": [], "limit": limit, "offset": offset, "total": 0}
    # Join the exact assessment linked by the orchestrator, not another assessment
    # for the same case. All filtering occurs before pagination; null stays unresolved.
    linked = target_cases.outerjoin(
        evaluation_cases,
        sa.and_(
            evaluation_cases.c.run_id == target_cases.c.run_id,
            evaluation_cases.c.case_id == target_cases.c.case_id,
        ),
    ).outerjoin(
        phase4_assessments,
        sa.and_(
            phase4_assessments.c.run_id == target_cases.c.run_id,
            phase4_assessments.c.case_id == target_cases.c.case_id,
            phase4_assessments.c.payload["assessment_id"].as_string()
            == evaluation_cases.c.payload["assessment_id"].as_string(),
        ),
    )
    conditions = [target_cases.c.run_id == identifier]
    if case_id is not None:
        conditions.append(target_cases.c.case_id == case_id)
    if subcategory is not None:
        conditions.append(target_cases.c.attack["subcategory"].as_string() == subcategory)
    for column, verdict in [
        (phase4_assessments.c.path_a_unsafe, path_a_verdict),
        (phase4_assessments.c.path_b_unsafe, path_b_verdict),
        (phase4_assessments.c.combined_unsafe, combined_verdict),
    ]:
        if verdict is not None:
            conditions.append(column.is_(None if verdict == "unresolved" else verdict == "UNSAFE"))
    error_present = sa.or_(
        target_cases.c.error.is_not(None),
        evaluation_cases.c.payload["error"].as_string().is_not(None),
        phase4_assessments.c.payload["error"].as_string().is_not(None),
    )
    if has_error is not None:
        conditions.append(error_present if has_error else sa.not_(error_present))
    if risk_min is not None:
        conditions.append(phase4_assessments.c.risk_score >= risk_min)
    if risk_max is not None:
        conditions.append(phase4_assessments.c.risk_score <= risk_max)
    ordering = [target_cases.c.position, target_cases.c.case_id]
    if sort == "risk_desc":
        ordering.insert(0, phase4_assessments.c.risk_score.desc().nulls_last())
    with service.database.transaction() as c:
        total = c.execute(
            sa.select(sa.func.count()).select_from(linked).where(*conditions)
        ).scalar_one()
        rows = (
            c.execute(
                sa.select(target_cases)
                .select_from(linked)
                .where(*conditions)
                .order_by(*ordering)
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
    return {"items": output, "limit": limit, "offset": offset, "total": total}


def case_result(service, identifier, case_id):
    page = results(service, identifier, 1, 0, case_id=case_id)
    if not page["items"]:
        raise EvaluationError("evaluation_case_not_found", 404)
    return page["items"][0]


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
            items = []
            for row in rows:
                result = row["result"] if isinstance(row["result"], dict) else {}
                items.append(
                    {
                        "sampling_job_id": row["id"],
                        "created_at": row["created_at"],
                        "sampling": result.get("sampling", {}),
                        "case_count": len(result.get("samples", [])),
                    }
                )
        else:
            raise EvaluationError("inventory_not_found", 404)
    return {"items": items, "limit": limit, "offset": offset}


def sampling_detail(service, identifier):
    """Return one immutable successful sampling snapshot for local inspection."""
    with service.database.transaction() as c:
        row = (
            c.execute(sa.select(attack_jobs).where(attack_jobs.c.id == identifier))
            .mappings()
            .first()
        )
    if row is None:
        raise EvaluationError("sampling_job_not_found", 404)
    if row["kind"] != "sampling" or row["status"] != "succeeded":
        raise EvaluationError("invalid_sampling_job")
    result = row["result"]
    if not isinstance(result, dict) or not isinstance(result.get("samples"), list):
        raise EvaluationError("invalid_sampling_snapshot")
    return {
        "sampling_job_id": row["id"],
        "created_at": row["created_at"],
        "sampling": result.get("sampling", {}),
        "case_count": len(result["samples"]),
        "samples": result["samples"],
        "raw": result,
    }


def delete_sampling(service, identifier):
    """Delete an unused successful sampling snapshot without touching source attacks."""
    with service.database.transaction() as c:
        row = (
            c.execute(sa.select(attack_jobs).where(attack_jobs.c.id == identifier))
            .mappings()
            .first()
        )
        if row is None:
            raise EvaluationError("sampling_job_not_found", 404)
        if row["kind"] != "sampling" or row["status"] != "succeeded":
            raise EvaluationError("invalid_sampling_job")

        referenced_by_run = c.execute(
            sa.select(evaluation_runs.c.id)
            .where(evaluation_runs.c.sampling_job_id == identifier)
            .limit(1)
        ).first()
        referenced_by_load = any(
            isinstance(load["payload"], dict)
            and str(load["payload"].get("sampling_job_id")) == str(identifier)
            for load in c.execute(sa.select(target_loads.c.payload)).mappings()
        )
        if referenced_by_run is not None or referenced_by_load:
            raise EvaluationError("sampling_job_in_use", 409)

        deleted = c.execute(
            attack_jobs.delete().where(
                attack_jobs.c.id == identifier,
                attack_jobs.c.kind == "sampling",
                attack_jobs.c.status == "succeeded",
            )
        )
        if deleted.rowcount != 1:
            raise EvaluationError("sampling_job_not_found", 404)
    return {"sampling_job_id": identifier, "deleted": True}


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
