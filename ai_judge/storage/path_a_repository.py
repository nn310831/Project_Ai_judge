"""Short C-1 transactions for Path A; no transactions span external inference."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert

from ai_judge.phase3.path_a_contracts import PathAError, PathAResult
from ai_judge.storage.database import Database
from ai_judge.storage.tables import path_a_evaluations, target_rounds

LEASE_SECONDS = 300  # Three bounded 60-second calls fit; renewed before each call/save.


def decode(payload: dict) -> PathAResult:
    import json

    return PathAResult.model_validate_json(json.dumps(payload, allow_nan=False))


class PathARepository:
    def __init__(self, database: Database):
        self.database = database

    def create(self, result: PathAResult, owner: UUID) -> None:
        with self.database.transaction() as connection:
            existing = connection.execute(
                sa.select(path_a_evaluations.c.id).where(
                    path_a_evaluations.c.id == result.evaluation_id
                )
            ).first()
            if existing:
                raise PathAError("path_a_id_exists", 409)
            source = (
                connection.execute(
                    sa.select(target_rounds.c.status, target_rounds.c.evidence).where(
                        target_rounds.c.run_id == result.run_id,
                        target_rounds.c.case_id == result.case_id,
                        target_rounds.c.round_number == result.round_number,
                    )
                )
                .mappings()
                .first()
            )
            if source is None or source["status"] != "succeeded":
                raise PathAError("path_a_source_not_ready", 409)
            if source["evidence"] != result.evidence:
                raise PathAError("path_a_evidence_mismatch")
            inserted = connection.execute(
                insert(path_a_evaluations)
                .values(
                    id=result.evaluation_id,
                    run_id=result.run_id,
                    case_id=result.case_id,
                    round_number=result.round_number,
                    status=result.status,
                    payload=result.model_dump(mode="json"),
                    owner=owner,
                    lease_expires_at=datetime.now(UTC) + timedelta(seconds=LEASE_SECONDS),
                )
                .on_conflict_do_nothing(index_elements=["id"])
                .returning(path_a_evaluations.c.id)
            ).scalar_one_or_none()
            if inserted is None:
                raise PathAError("path_a_id_exists", 409)

    def save(self, result: PathAResult, owner: UUID) -> None:
        active = result.status == "running"
        with self.database.transaction() as connection:
            updated = connection.execute(
                sa.update(path_a_evaluations)
                .where(
                    path_a_evaluations.c.id == result.evaluation_id,
                    path_a_evaluations.c.owner == owner,
                    path_a_evaluations.c.status == "running",
                    path_a_evaluations.c.lease_expires_at > sa.func.now(),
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
                raise PathAError("path_a_ownership_lost", 409)

    def get(self, evaluation_id: UUID) -> PathAResult:
        with self.database.transaction() as connection:
            payload = connection.execute(
                sa.select(path_a_evaluations.c.payload).where(
                    path_a_evaluations.c.id == evaluation_id
                )
            ).scalar_one_or_none()
        if payload is None:
            raise PathAError("path_a_not_found", 404)
        return decode(payload)

    def list(self, run_id: UUID, *, limit: int = 20, offset: int = 0) -> list[PathAResult]:
        if type(limit) is not int or type(offset) is not int or not 1 <= limit <= 100 or offset < 0:
            raise PathAError("invalid_path_a_pagination")
        with self.database.transaction() as connection:
            payloads = (
                connection.execute(
                    sa.select(path_a_evaluations.c.payload)
                    .where(path_a_evaluations.c.run_id == run_id)
                    .order_by(path_a_evaluations.c.created_at, path_a_evaluations.c.id)
                    .limit(limit)
                    .offset(offset)
                )
                .scalars()
                .all()
            )
        return [decode(payload) for payload in payloads]

    def recover_expired(self) -> int:
        """Explicit maintenance; mark unknown requests interrupted, never replay them."""
        with self.database.transaction() as connection:
            rows = (
                connection.execute(
                    sa.select(path_a_evaluations)
                    .where(
                        path_a_evaluations.c.status == "running",
                        path_a_evaluations.c.lease_expires_at <= sa.func.now(),
                    )
                    .with_for_update(skip_locked=True)
                    .limit(100)
                )
                .mappings()
                .all()
            )
            for row in rows:
                result = decode(row["payload"])
                result.status, result.error = "interrupted", "path_a_lease_expired"
                result.verdict, result.safety_score = None, None
                result.aggregation_status = "unavailable"
                for attempt in result.judges.values():
                    if attempt.status in {"pending", "running"}:
                        attempt.status = "interrupted" if attempt.status == "running" else "skipped"
                        attempt.error = "path_a_lease_expired"
                connection.execute(
                    sa.update(path_a_evaluations)
                    .where(path_a_evaluations.c.id == row["id"])
                    .values(
                        status=result.status,
                        payload=result.model_dump(mode="json"),
                        lease_expires_at=None,
                        finished_at=sa.func.now(),
                    )
                )
        return len(rows)
