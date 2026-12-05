from datetime import UTC, datetime
from uuid import UUID, uuid4

import sqlalchemy as sa

from ai_judge.storage.tables import evaluation_runs, target_configs, target_loads, target_runs


class TargetRepository:
    """C-1 transaction-bound persistence for block 2; no HTTP dependency."""

    def __init__(self, connection: sa.Connection):
        self.connection = connection

    def add_config(self, payload: dict) -> UUID:
        identifier = uuid4()
        self.connection.execute(target_configs.insert().values(id=identifier, payload=payload))
        return identifier

    def get_config(self, identifier: UUID) -> dict | None:
        row = (
            self.connection.execute(
                sa.select(target_configs).where(
                    target_configs.c.id == identifier,
                )
            )
            .mappings()
            .first()
        )
        return None if row is None else dict(row)

    def list_configs(self) -> list[dict]:
        rows = self.connection.execute(
            sa.select(target_configs).order_by(
                target_configs.c.created_at.desc(), target_configs.c.id
            )
        ).mappings()
        return [dict(row) for row in rows]

    def update_config(self, identifier: UUID, payload: dict) -> bool:
        result = self.connection.execute(
            target_configs.update().where(target_configs.c.id == identifier).values(payload=payload)
        )
        return result.rowcount == 1

    def delete_config(self, identifier: UUID) -> bool:
        result = self.connection.execute(
            target_configs.delete().where(target_configs.c.id == identifier)
        )
        return result.rowcount == 1

    def has_loads(self, identifier: UUID) -> bool:
        return (
            self.connection.execute(
                sa.select(target_loads.c.id)
                .where(
                    target_loads.c.model_config_id == identifier,
                    target_loads.c.status == "active",
                )
                .limit(1)
            ).first()
            is not None
        )

    def list_loads(self) -> list[dict]:
        return [
            dict(row)
            for row in self.connection.execute(
                sa.select(target_loads).order_by(
                    target_loads.c.created_at.desc(), target_loads.c.id
                )
            ).mappings()
        ]

    def add_load(self, model_config_id: UUID, payload: dict) -> UUID:
        identifier = uuid4()
        self.connection.execute(
            target_loads.insert().values(
                id=identifier,
                model_config_id=model_config_id,
                payload=payload,
                status="active",
            )
        )
        return identifier

    def get_load(self, identifier: UUID, *, for_update: bool = False) -> dict | None:
        query = sa.select(target_loads).where(target_loads.c.id == identifier)
        if for_update:
            query = query.with_for_update()
        row = self.connection.execute(query).mappings().first()
        return None if row is None else dict(row)

    def has_active_use(self, load_id: UUID, model_config_id: UUID | None) -> bool:
        if (
            self.connection.execute(
                sa.select(target_runs.c.id)
                .where(
                    target_runs.c.load_id == load_id,
                    target_runs.c.status.in_(["queued", "running"]),
                )
                .limit(1)
            ).first()
            is not None
        ):
            return True
        if model_config_id is None:
            return False
        rows = self.connection.execute(
            sa.select(evaluation_runs.c.payload).where(
                evaluation_runs.c.status.in_(["queued", "running"])
            )
        ).mappings()
        for row in rows:
            payload = row["payload"]
            request = (
                payload.get("public", {}).get("request", {}) if isinstance(payload, dict) else {}
            )
            if str(request.get("model_config_id")) == str(model_config_id):
                return True
        return False

    def has_target_runs(self, load_id: UUID) -> bool:
        return (
            self.connection.execute(
                sa.select(target_runs.c.id).where(target_runs.c.load_id == load_id).limit(1)
            ).first()
            is not None
        )

    def release_load(self, identifier: UUID) -> bool:
        result = self.connection.execute(
            target_loads.update()
            .where(target_loads.c.id == identifier, target_loads.c.status == "active")
            .values(status="released", released_at=datetime.now(UTC))
        )
        return result.rowcount == 1

    def delete_load(self, identifier: UUID) -> bool:
        result = self.connection.execute(
            target_loads.delete().where(
                target_loads.c.id == identifier, target_loads.c.status == "released"
            )
        )
        return result.rowcount == 1
