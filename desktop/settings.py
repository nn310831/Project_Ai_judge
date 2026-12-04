"""Private per-user configuration; never read the repository .env implicitly."""

import json
import os
import stat
import sys
import tempfile
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator


class DesktopSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    database_url: SecretStr | None = None
    allowed_base_urls: list[str] = Field(default_factory=lambda: ["http://127.0.0.1:11434"])
    model_dir: str = ""
    device: Literal["auto", "cpu", "mps", "cuda"] = "auto"
    precision: Literal["bf16", "float16", "float32"] = "bf16"
    load_in_4bit: bool = False
    cuda_device_index: int = Field(default=0, ge=0, le=63)
    max_input_tokens: int = Field(default=8192, ge=128, le=131072)
    # Evidence reference stays file-only, matching the existing evaluation contract.
    affordrank_validation_reference: str | None = Field(default=None, min_length=1, max_length=200)
    hardware_profile: str = Field(default="unverified", pattern=r"^[a-zA-Z0-9_.-]{1,100}$")
    # Explicit local synthetic verification only; never auto-enabled by the launcher.
    target_mock_enabled: bool = False
    judge_mock_enabled: bool = False
    path_b_mock_enabled: bool = False

    @field_validator("database_url")
    @classmethod
    def database(cls, value):
        if value is not None:
            from ai_judge.config import Settings

            Settings(_env_file=None, database_url=value)
        return value

    @field_validator("model_dir")
    @classmethod
    def absolute_model_path(cls, value):
        if value and (not Path(value).expanduser().is_absolute() or len(value) > 4096):
            raise ValueError("Use an absolute model directory")
        return value

    @field_validator("allowed_base_urls")
    @classmethod
    def endpoints(cls, values):
        from ai_judge.phase2.contracts import TargetConfig

        if not 1 <= len(values) <= 20:
            raise ValueError("Specify 1..20 authorized endpoints")
        return [TargetConfig(base_url=v, model="validation-only").base_url for v in values]

    def environment(self, token: str, directory: Path) -> dict[str, str]:
        result = {
            "AI_JUDGE_TARGET_API_TOKEN": token,
            "AI_JUDGE_TARGET_ALLOWED_BASE_URLS": json.dumps(self.allowed_base_urls),
            "AI_JUDGE_PATH_B_MODEL_DIR": str(
                Path(self.model_dir).expanduser() if self.model_dir else directory / "models"
            ),
            "AI_JUDGE_PATH_B_DEVICE": self.device,
            "AI_JUDGE_PATH_B_PRECISION": self.precision,
            "AI_JUDGE_PATH_B_LOAD_IN_4BIT": str(self.load_in_4bit).lower(),
            "AI_JUDGE_PATH_B_HARDWARE_PROFILE": self.hardware_profile,
            "AI_JUDGE_PATH_B_CUDA_DEVICE_INDEX": str(self.cuda_device_index),
            "AI_JUDGE_PATH_B_MAX_INPUT_TOKENS": str(self.max_input_tokens),
            "AI_JUDGE_TARGET_MOCK_ENABLED": str(self.target_mock_enabled).lower(),
            "AI_JUDGE_PATH_B_MOCK_ENABLED": str(self.path_b_mock_enabled).lower(),
            "AI_JUDGE_DB_CONNECT_TIMEOUT": "2",
            "AI_JUDGE_DB_STATEMENT_TIMEOUT_MS": "3000",
        }
        for judge in ("GPT", "CLAUDE", "GEMINI"):
            result[f"AI_JUDGE_{judge}_MOCK_ENABLED"] = str(self.judge_mock_enabled).lower()
        if self.database_url:
            result["AI_JUDGE_DATABASE_URL"] = self.database_url.get_secret_value()
        if self.affordrank_validation_reference:
            result["AI_JUDGE_EVALUATION_AFFORDRANK_VALIDATION_REFERENCE"] = (
                self.affordrank_validation_reference
            )
        return result

    def public(self):
        return {
            **self.model_dump(exclude={"database_url"}),
            "database_configured": self.database_url is not None,
        }


def data_directory(override=None):
    if override:
        return Path(override).expanduser().resolve()
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/AI Judge"
    if sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA")
        root = Path(local_app_data) if local_app_data else Path.home() / "AppData/Local"
        return root / "AI Judge"
    raise RuntimeError("desktop_platform_not_validated")


def load_settings(directory):
    path = directory / "desktop.json"
    if not path.exists():
        return DesktopSettings()
    if path.is_symlink() or (
        sys.platform != "win32" and path.stat().st_mode & (stat.S_IRWXG | stat.S_IRWXO)
    ):
        raise ValueError("desktop_settings_permissions")
    if path.stat().st_size > 64000:
        raise ValueError("desktop_settings_too_large")
    return DesktopSettings.model_validate_json(path.read_text())


def save_settings(directory, value):
    payload = value.model_dump(mode="json", exclude={"database_url"})
    payload["database_url"] = value.database_url.get_secret_value() if value.database_url else None
    descriptor, temporary = tempfile.mkstemp(prefix=".settings-", dir=directory)
    try:
        with os.fdopen(descriptor, "w") as stream:
            if hasattr(os, "fchmod"):
                os.fchmod(stream.fileno(), 0o600)
            json.dump(payload, stream, ensure_ascii=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, directory / "desktop.json")
    finally:
        Path(temporary).unlink(missing_ok=True)


def apply_environment(settings, token, directory):
    # A packaged launch must not inherit unrelated development DB credentials or .env.
    for key in list(os.environ):
        if key.startswith("AI_JUDGE_"):
            del os.environ[key]
    os.environ.update(settings.environment(token, directory))
    os.chdir(directory)
