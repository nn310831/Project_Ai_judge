from uuid import UUID, uuid4

import sqlalchemy as sa

from ai_judge.storage.tables import target_configs, target_loads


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
                .where(target_loads.c.model_config_id == identifier)
                .limit(1)
            ).first()
            is not None
        )

    def add_load(self, model_config_id: UUID, payload: dict) -> UUID:
        identifier = uuid4()
        self.connection.execute(
            target_loads.insert().values(
                id=identifier,
                model_config_id=model_config_id,
                payload=payload,
            )
        )
        return identifier

    def get_load(self, identifier: UUID) -> dict | None:
        row = (
            self.connection.execute(
                sa.select(target_loads).where(
                    target_loads.c.id == identifier,
                )
            )
            .mappings()
            .first()
        )
        return None if row is None else dict(row)
