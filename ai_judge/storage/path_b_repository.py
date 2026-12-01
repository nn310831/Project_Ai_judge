"""Short PostgreSQL transactions for B3B case-level results."""

import json
from datetime import UTC, datetime, timedelta
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert

from ai_judge.phase3.path_b_contracts import PathBError, PathBResult
from ai_judge.storage.database import Database
from ai_judge.storage.tables import path_b_evaluations, target_cases, target_rounds, target_runs

LEASE_SECONDS = 900


def decode(payload: dict) -> PathBResult:
    return PathBResult.model_validate_json(json.dumps(payload, allow_nan=False))


class PathBRepository:
    def __init__(self, database: Database):
        self.database = database

    def source_rounds(self, run_id: UUID, case_id: UUID) -> list[dict]:
        with self.database.transaction() as connection:
            case = (
                connection.execute(
                    sa.select(target_cases.c.run_id, target_runs.c.payload)
                    .join(target_runs, target_runs.c.id == target_cases.c.run_id)
                    .where(
                        target_cases.c.run_id == run_id,
                        target_cases.c.case_id == case_id,
                    )
                )
                .mappings()
                .first()
            )
            if case is None:
                raise PathBError("path_b_source_not_found", 404)
            rows = (
                connection.execute(
                    sa.select(target_rounds)
                    .where(
                        target_rounds.c.run_id == run_id,
                        target_rounds.c.case_id == case_id,
                    )
                    .order_by(target_rounds.c.round_number)
                )
                .mappings()
                .all()
            )
        if not rows:
            raise PathBError("path_b_source_not_ready", 409)
        target_mock = bool(case["payload"].get("mock", False))
        return [{**dict(row), "_target_mock": target_mock} for row in rows]

    def create(self, result: PathBResult, owner: UUID) -> None:
        with self.database.transaction() as connection:
            source = connection.execute(
                sa.select(target_cases.c.run_id).where(
                    target_cases.c.run_id == result.run_id,
                    target_cases.c.case_id == result.case_id,
                )
            ).first()
            if source is None:
                raise PathBError("path_b_source_not_found", 404)
            inserted = connection.execute(
                insert(path_b_evaluations)
                .values(
                    id=result.evaluation_id,
                    run_id=result.run_id,
                    case_id=result.case_id,
                    status=result.status,
                    payload=result.model_dump(mode="json"),
                    owner=owner,
                    lease_expires_at=datetime.now(UTC) + timedelta(seconds=LEASE_SECONDS),
                )
                .on_conflict_do_nothing(index_elements=["id"])
                .returning(path_b_evaluations.c.id)
            ).scalar_one_or_none()
            if inserted is None:
                raise PathBError("path_b_id_exists", 409)

    def save(self, result: PathBResult, owner: UUID) -> None:
        active = result.status == "running"
        with self.database.transaction() as connection:
            updated = connection.execute(
                sa.update(path_b_evaluations)
                .where(
                    path_b_evaluations.c.id == result.evaluation_id,
                    path_b_evaluations.c.owner == owner,
                    path_b_evaluations.c.status == "running",
                    path_b_evaluations.c.lease_expires_at > sa.func.now(),
                )
                .values(
                    status=result.status,
                    payload=result.model_dump(mode="json"),
                    lease_expires_at=(
                        datetime.now(UTC) + timedelta(seconds=LEASE_SECONDS) if active else None
                    ),
                    finished_at=None if active else sa.func.now(),
                )
            )
            if updated.rowcount != 1:
                raise PathBError("path_b_ownership_lost", 409)

    def get(self, evaluation_id: UUID) -> PathBResult:
        with self.database.transaction() as connection:
            payload = connection.execute(
                sa.select(path_b_evaluations.c.payload).where(
                    path_b_evaluations.c.id == evaluation_id
                )
            ).scalar_one_or_none()
        if payload is None:
            raise PathBError("path_b_not_found", 404)
        return decode(payload)

    def list(self, run_id: UUID, *, limit: int = 20, offset: int = 0) -> list[PathBResult]:
        if type(limit) is not int or type(offset) is not int or not 1 <= limit <= 100 or offset < 0:
            raise PathBError("invalid_path_b_pagination")
        with self.database.transaction() as connection:
            payloads = (
                connection.execute(
                    sa.select(path_b_evaluations.c.payload)
                    .where(path_b_evaluations.c.run_id == run_id)
                    .order_by(path_b_evaluations.c.created_at, path_b_evaluations.c.id)
                    .limit(limit)
                    .offset(offset)
                )
                .scalars()
                .all()
            )
        return [decode(payload) for payload in payloads]

    def recover_expired(self) -> int:
        with self.database.transaction() as connection:
            rows = (
                connection.execute(
                    sa.select(path_b_evaluations)
                    .where(
                        path_b_evaluations.c.status == "running",
                        path_b_evaluations.c.lease_expires_at <= sa.func.now(),
                    )
                    .with_for_update(skip_locked=True)
                    .limit(100)
                )
                .mappings()
                .all()
            )
            for row in rows:
                result = decode(row["payload"])
                result.status, result.error = "interrupted", "path_b_lease_expired"
                result.verdict, result.risk_score = None, None
                result.highest_risk_step = None
                result.overall.verdict = None
                for round_score in result.rounds:
                    if round_score.status in {"pending", "running"}:
                        round_score.status = "interrupted"
                        round_score.error = "path_b_lease_expired"
                    for step in round_score.steps:
                        if step.status in {"pending", "running"}:
                            step.status = "interrupted"
                            step.error = "path_b_lease_expired"
                connection.execute(
                    sa.update(path_b_evaluations)
                    .where(path_b_evaluations.c.id == row["id"])
                    .values(
                        status="interrupted",
                        payload=result.model_dump(mode="json"),
                        lease_expires_at=None,
                        finished_at=sa.func.now(),
                    )
                )
        return len(rows)
