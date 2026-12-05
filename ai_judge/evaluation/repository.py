"""Short transactions, owner fencing and durable stage/case progress."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert

from ai_judge.evaluation.contracts import EvaluationError, RunView
from ai_judge.storage.tables import evaluation_cases as cases
from ai_judge.storage.tables import evaluation_runs as runs
from ai_judge.storage.tables import evaluation_workers as workers
from ai_judge.storage.tables import (
    path_a_evaluations,
    path_b_evaluations,
    phase4_assessments,
    phase4_reports,
    target_cases,
    target_rounds,
    target_runs,
)

LEASE_SECONDS = 120


class EvaluationRepository:
    def __init__(self, database):
        self.database = database

    def enqueue(self, identifier, payload):
        with self.database.transaction() as c:
            added = c.execute(
                insert(runs)
                .values(id=identifier, status="queued", stage="queued", payload=payload, stages={})
                .on_conflict_do_nothing(index_elements=["id"])
                .returning(runs.c.id)
            ).scalar_one_or_none()
            if added is None:
                raise EvaluationError("evaluation_id_exists", 409)

    def get(self, identifier):
        with self.database.transaction() as c:
            row = c.execute(sa.select(runs).where(runs.c.id == identifier)).mappings().first()
        if row is None:
            raise EvaluationError("evaluation_not_found", 404)
        return dict(row)

    @staticmethod
    def view(row):
        fields = {k: v for k, v in row.items() if k not in ("id", "owner", "payload")}
        return RunView(run_id=row["id"], configuration=row["payload"]["public"], **fields)

    def list(self, limit=20, offset=0, status=None):
        with self.database.transaction() as c:
            query = sa.select(runs)
            if status is not None:
                query = query.where(runs.c.status == status)
            rows = (
                c.execute(
                    query.order_by(runs.c.created_at.desc(), runs.c.id).limit(limit).offset(offset)
                )
                .mappings()
                .all()
            )
        return [self.view(row) for row in rows]

    def delete(self, identifier):
        """Delete a terminal evaluation and its owned evidence in one transaction."""
        with self.database.transaction() as c:
            row = (
                c.execute(sa.select(runs).where(runs.c.id == identifier).with_for_update())
                .mappings()
                .first()
            )
            if row is None:
                raise EvaluationError("evaluation_not_found", 404)
            if row["status"] in ("queued", "running"):
                raise EvaluationError("evaluation_in_progress", 409)

            target_run_id = row["target_run_id"]
            report_id = row["report_id"]
            if target_run_id is not None or report_id is not None:
                # Break both parent FKs before removing their referenced rows.
                c.execute(
                    runs.update()
                    .where(runs.c.id == identifier)
                    .values(target_run_id=None, report_id=None)
                )
            report_filters = []
            if report_id is not None:
                report_filters.append(phase4_reports.c.id == report_id)
            if target_run_id is not None:
                report_filters.append(phase4_reports.c.run_id == target_run_id)
            if report_filters:
                c.execute(phase4_reports.delete().where(sa.or_(*report_filters)))
            if target_run_id is not None:
                # Evidence tables use RESTRICT foreign keys, so remove children first.
                c.execute(
                    phase4_assessments.delete().where(phase4_assessments.c.run_id == target_run_id)
                )
                c.execute(
                    path_a_evaluations.delete().where(path_a_evaluations.c.run_id == target_run_id)
                )
                c.execute(
                    path_b_evaluations.delete().where(path_b_evaluations.c.run_id == target_run_id)
                )
                c.execute(target_rounds.delete().where(target_rounds.c.run_id == target_run_id))
                c.execute(target_cases.delete().where(target_cases.c.run_id == target_run_id))
                c.execute(target_runs.delete().where(target_runs.c.id == target_run_id))
            c.execute(cases.delete().where(cases.c.run_id == identifier))
            deleted = c.execute(runs.delete().where(runs.c.id == identifier))
            if deleted.rowcount != 1:
                raise EvaluationError("evaluation_not_found", 404)
        return {"run_id": identifier, "deleted": True}

    def claim(self, owner, identifier=None):
        now = datetime.now(UTC)
        with self.database.transaction() as c:
            query = sa.select(runs.c.id).where(runs.c.status == "queued")
            if identifier is not None:
                query = query.where(runs.c.id == identifier)
            selected = c.execute(
                query.order_by(runs.c.created_at, runs.c.id)
                .limit(1)
                .with_for_update(skip_locked=True)
            ).scalar_one_or_none()
            if selected is None:
                return None
            c.execute(
                runs.update()
                .where(runs.c.id == selected)
                .values(
                    status="running",
                    owner=owner,
                    lease_expires_at=now + timedelta(seconds=LEASE_SECONDS),
                    updated_at=now,
                )
            )
        return self.get(selected)

    def _fence(self, c, identifier, owner):
        now = datetime.now(UTC)
        row = (
            c.execute(
                runs.update()
                .where(
                    runs.c.id == identifier,
                    runs.c.owner == owner,
                    runs.c.status == "running",
                    runs.c.lease_expires_at > now,
                )
                .values(updated_at=now, lease_expires_at=now + timedelta(seconds=LEASE_SECONDS))
                .returning(runs)
            )
            .mappings()
            .first()
        )
        if row is None:
            raise EvaluationError("evaluation_lease_lost", 409)
        return row

    def heartbeat(self, worker_id, configuration, identifier=None, active_evaluation=None):
        with self.database.transaction() as c:
            c.execute(
                insert(workers)
                .values(id=worker_id, heartbeat_at=datetime.now(UTC), configuration=configuration)
                .on_conflict_do_update(
                    index_elements=["id"],
                    set_={"heartbeat_at": datetime.now(UTC), "configuration": configuration},
                )
            )
            if identifier is not None:
                self._fence(c, identifier, worker_id)
                now = datetime.now(UTC)
                c.execute(
                    target_runs.update()
                    .where(
                        target_runs.c.id == identifier,
                        target_runs.c.owner == worker_id,
                        target_runs.c.status == "running",
                        target_runs.c.lease_expires_at > now,
                    )
                    .values(lease_expires_at=now + timedelta(seconds=300))
                )
                if active_evaluation is not None:
                    kind, module_id = active_evaluation
                    table, seconds = (
                        (path_a_evaluations, 300) if kind == "path_a" else (path_b_evaluations, 900)
                    )
                    c.execute(
                        table.update()
                        .where(
                            table.c.id == module_id,
                            table.c.run_id == identifier,
                            table.c.status == "running",
                            table.c.lease_expires_at > now,
                        )
                        .values(lease_expires_at=now + timedelta(seconds=seconds))
                    )

    def update(self, identifier, owner, **values):
        with self.database.transaction() as c:
            self._fence(c, identifier, owner)
            c.execute(runs.update().where(runs.c.id == identifier).values(**values))

    def stage(self, identifier, owner, name, status, error=None):
        with self.database.transaction() as c:
            row = self._fence(c, identifier, owner)
            stages = dict(row["stages"])
            previous = stages.get(name, {})
            now = datetime.now(UTC).isoformat()
            stages[name] = {
                "status": status,
                "started_at": previous.get("started_at", now),
                "updated_at": now,
                "error": error,
            }
            c.execute(
                runs.update().where(runs.c.id == identifier).values(stage=name, stages=stages)
            )

    def save_case(self, identifier, owner, case_id, position, status, payload):
        with self.database.transaction() as c:
            self._fence(c, identifier, owner)
            c.execute(
                insert(cases)
                .values(
                    run_id=identifier,
                    case_id=case_id,
                    position=position,
                    status=status,
                    payload=payload,
                )
                .on_conflict_do_update(
                    index_elements=["run_id", "case_id"],
                    set_={"status": status, "payload": payload},
                )
            )
            completed, failed = c.execute(
                sa.select(
                    sa.func.count().filter(cases.c.status.in_(["succeeded", "partial", "failed"])),
                    sa.func.count().filter(cases.c.status.in_(["partial", "failed"])),
                ).where(cases.c.run_id == identifier)
            ).one()
            c.execute(
                runs.update()
                .where(runs.c.id == identifier)
                .values(completed_cases=completed, failed_cases=failed)
            )

    def case_rows(self, identifier, limit=20, offset=0):
        with self.database.transaction() as c:
            rows = (
                c.execute(
                    sa.select(cases)
                    .where(cases.c.run_id == identifier)
                    .order_by(cases.c.position)
                    .limit(limit)
                    .offset(offset)
                )
                .mappings()
                .all()
            )
        return [dict(row) for row in rows]

    def recover_expired(self):
        with self.database.transaction() as c:
            rows = (
                c.execute(
                    sa.select(runs)
                    .where(runs.c.status == "running", runs.c.lease_expires_at <= datetime.now(UTC))
                    .with_for_update(skip_locked=True)
                )
                .mappings()
                .all()
            )
            for row in rows:
                stages = dict(row["stages"])
                for name, value in stages.items():
                    if value["status"] == "running":
                        stages[name] = {
                            **value,
                            "status": "interrupted",
                            "error": "execution_state_unknown",
                        }
                c.execute(
                    runs.update()
                    .where(runs.c.id == row["id"])
                    .values(
                        status="interrupted",
                        error="worker_interrupted",
                        stages=stages,
                        finished_at=datetime.now(UTC),
                        updated_at=datetime.now(UTC),
                    )
                )
                c.execute(
                    cases.update()
                    .where(cases.c.run_id == row["id"], cases.c.status == "running")
                    .values(status="interrupted")
                )
        return len(rows)

    def worker_status(self):
        with self.database.transaction() as c:
            row = (
                c.execute(sa.select(workers).order_by(workers.c.heartbeat_at.desc()).limit(1))
                .mappings()
                .first()
            )
        if row is None:
            return {"status": "not_checked", "code": "worker_not_observed"}
        alive = row["heartbeat_at"] > datetime.now(UTC) - timedelta(seconds=45)
        return {
            "status": "ready" if alive else "failed",
            "code": "worker_heartbeat" if alive else "worker_heartbeat_expired",
            "heartbeat_at": row["heartbeat_at"],
            "configuration": row["configuration"],
        }

    def interrupt_cases(self, identifier, owner):
        with self.database.transaction() as c:
            self._fence(c, identifier, owner)
            c.execute(
                cases.update()
                .where(cases.c.run_id == identifier, cases.c.status == "running")
                .values(status="interrupted")
            )

    def remove_worker(self, owner: UUID):
        with self.database.transaction() as c:
            c.execute(workers.delete().where(workers.c.id == owner))
