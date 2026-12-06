from uuid import UUID

from ai_judge.phase2.contracts import TargetConfig, TargetError
from ai_judge.phase2.settings import TargetSettings
from ai_judge.storage.database import Database
from ai_judge.storage.target_repository import TargetRepository


class ConfigurationService:
    def __init__(self, database: Database, settings: TargetSettings):
        self.database, self.settings = database, settings

    def validate_endpoint(self, config: TargetConfig):
        allowed = {url.rstrip("/") for url in self.settings.allowed_base_urls}
        if config.base_url not in allowed:
            raise TargetError("endpoint_not_allowed", 403)

    def create(self, config: TargetConfig) -> UUID:
        self.validate_endpoint(config)
        with self.database.transaction() as connection:
            return TargetRepository(connection).add_config(config.model_dump(mode="json"))

    def list(self) -> list[dict]:
        with self.database.transaction() as connection:
            rows = TargetRepository(connection).list_configs()
        values = []
        for row in rows:
            config = TargetConfig.model_validate(row["payload"])
            try:
                self.validate_endpoint(config)
            except TargetError:
                continue
            values.append(
                {
                    "model_config_id": row["id"],
                    "configuration": config,
                    "created_at": row["created_at"],
                }
            )
        return values

    def update(self, identifier: UUID, config: TargetConfig) -> None:
        self.validate_endpoint(config)
        with self.database.transaction() as connection:
            repository = TargetRepository(connection)
            if not repository.update_config(identifier, config.model_dump(mode="json")):
                raise TargetError("model_config_not_found", 404)

    def delete(self, identifier: UUID) -> None:
        with self.database.transaction() as connection:
            repository = TargetRepository(connection)
            if repository.get_config(identifier) is None:
                raise TargetError("model_config_not_found", 404)
            if repository.has_loads(identifier):
                raise TargetError("model_config_in_use", 409)
            if not repository.delete_config(identifier):
                raise TargetError("model_config_not_found", 404)

    def get(self, identifier: UUID) -> TargetConfig:
        with self.database.transaction() as connection:
            row = TargetRepository(connection).get_config(identifier)
        if row is None:
            raise TargetError("model_config_not_found", 404)
        config = TargetConfig.model_validate(row["payload"])
        self.validate_endpoint(config)
        return config
