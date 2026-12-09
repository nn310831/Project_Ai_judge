"""B3A-4 local immutable configuration; credentials never enter public views."""

import json
import os
import re
import stat
import tempfile
from pathlib import Path
from uuid import UUID, uuid4

from pydantic import ConfigDict, Field, SecretStr, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from ai_judge.contracts import Contract, Text
from ai_judge.phase1.importers import strict_json
from ai_judge.phase3.inputs import JudgePolicy

# Accommodate JSON escaping (up to six characters per policy character)
# within the validated 64,000-character rubric and bounded remaining fields.
MAX_CONFIG_CHARACTERS = 512000


class GeminiError(Exception):
    def __init__(self, code: str, status: int = 422):
        super().__init__(code)
        self.code, self.status = code, status


class GeminiSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AI_JUDGE_GEMINI_", env_file=".env", extra="ignore", hide_input_in_errors=True
    )
    max_concurrency: int = Field(default=2, ge=1, le=16)


class GeminiConfiguration(Contract):
    enabled: bool = False
    model: Text = Field(max_length=200, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
    policy: JudgePolicy
    temperature: float | None = Field(default=None, ge=0, le=2)
    max_output_tokens: int = Field(default=2048, ge=1, le=8192)
    timeout_seconds: float = Field(default=30, ge=1, le=60)
    max_response_bytes: int = Field(default=1_000_000, ge=100, le=5_000_000)
    max_input_characters: int = Field(default=128000, ge=1000, le=1000000)

    @field_validator("model")
    @classmethod
    def no_whitespace(cls, value):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value):
            raise ValueError("Use a bare Gemini model identifier without path or query")
        return value

    @field_validator("policy")
    @classmethod
    def bounded_policy(cls, value):
        if len(value.instructions) > 64000 or len(value.judge_version) > 200:
            raise ValueError("Policy is too long")
        return value


class GeminiConfigWrite(GeminiConfiguration):
    model_config = ConfigDict(hide_input_in_errors=True)
    api_key: SecretStr | None = Field(default=None, exclude=True)

    @field_validator("api_key")
    @classmethod
    def valid_key(cls, value):
        if value is not None:
            raw = value.get_secret_value()
            if not raw or len(raw) > 4096 or any(char.isspace() for char in raw):
                raise ValueError("Invalid API key")
        return value

    @model_validator(mode="after")
    def real_requires_key(self):
        if self.enabled and self.api_key is None:
            raise ValueError("Enabled real judge requires API key")
        return self


class GeminiConfigStore:
    def __init__(self, directory: Path = Path("config/local/judges/gemini")):
        self.directory = directory

    def create(self, config: GeminiConfigWrite) -> UUID:
        # Revalidate even if an internal caller used model_construct or mutated fields.
        data = config.model_dump()
        data["api_key"] = config.api_key.get_secret_value() if config.api_key is not None else None
        try:
            GeminiConfigWrite.model_validate(data)
        except ValidationError:
            raise GeminiError("invalid_gemini_config") from None
        identifier = uuid4()
        temporary = None
        try:
            self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            descriptor, temporary = tempfile.mkstemp(prefix=".gemini-", dir=self.directory)
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                os.fchmod(stream.fileno(), 0o600)
                json.dump(data, stream, ensure_ascii=False, allow_nan=False)
                stream.flush()
                os.fsync(stream.fileno())
            # Atomic publication without overwriting any existing configuration.
            os.link(temporary, self.directory / f"{identifier}.json")
            return identifier
        except OSError:
            raise GeminiError("gemini_config_storage_unavailable", 503) from None
        finally:
            if temporary is not None:
                try:
                    os.unlink(temporary)
                except OSError:
                    pass

    def list(self) -> list[dict]:
        """Return safe metadata for all valid saved configurations."""
        if not self.directory.is_dir():
            return []
        values = []
        for path in sorted(self.directory.glob("*.json")):
            try:
                identifier = UUID(path.stem)
                values.append(self.public_view(identifier))
            except (ValueError, GeminiError):
                continue
        return values

    def delete(self, config_id: UUID) -> None:
        if not isinstance(config_id, UUID):
            raise GeminiError("invalid_gemini_config_id")
        path = self.directory / f"{config_id}.json"
        try:
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077:
                raise GeminiError("gemini_config_permissions_invalid", 503)
            path.unlink()
        except FileNotFoundError:
            raise GeminiError("gemini_config_not_found", 404) from None
        except GeminiError:
            raise
        except OSError:
            raise GeminiError("gemini_config_storage_unavailable", 503) from None

    def get(self, config_id: UUID) -> GeminiConfigWrite:
        if not isinstance(config_id, UUID):
            raise GeminiError("invalid_gemini_config_id")
        try:
            descriptor = os.open(self.directory / f"{config_id}.json", os.O_RDONLY | os.O_NOFOLLOW)
            with os.fdopen(descriptor, "r", encoding="utf-8") as stream:
                info = os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077:
                    raise GeminiError("gemini_config_permissions_invalid", 503)
                raw = stream.read(MAX_CONFIG_CHARACTERS + 1)
                if len(raw) > MAX_CONFIG_CHARACTERS:
                    raise GeminiError("invalid_saved_gemini_config", 503)
            return GeminiConfigWrite.model_validate(strict_json(raw))
        except FileNotFoundError:
            raise GeminiError("gemini_config_not_found", 404) from None
        except OSError:
            raise GeminiError("gemini_config_storage_unavailable", 503) from None
        except (ValueError, TypeError, RecursionError):
            raise GeminiError("invalid_saved_gemini_config", 503) from None

    def public_view(self, config_id: UUID) -> dict:
        config = self.get(config_id)
        return {
            "judge_config_id": config_id,
            "configuration": config.model_dump(),
            "api_key_configured": config.api_key is not None,
        }
