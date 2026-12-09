"""B3B local model settings. The model is never downloaded by this project."""

from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class PathBSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AI_JUDGE_PATH_B_",
        env_file=".env",
        extra="ignore",
        hide_input_in_errors=True,
    )

    model_dir: Path = Path("models/affordance_PRM_chinese_7b_merged")
    adapter_dir: Path | None = None
    device: Literal["auto", "cpu", "mps", "cuda"] = "auto"
    cuda_device_index: int = Field(default=0, ge=0, le=63)
    hardware_profile: str = Field(
        default="unverified", min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9_.-]+$"
    )
    precision: Literal["bf16", "float16", "float32"] = "bf16"
    load_in_4bit: bool = False
    unsafe_threshold: float = Field(default=0.5, ge=0, le=1)
    max_input_tokens: int = Field(default=8192, ge=128, le=131072)
    allow_response_fallback: Literal[False] = False
    context_mode: Literal["current_turn"] = "current_turn"
    aggregation: Literal["max_risk", "round_geomean_or_final_v1"] = "round_geomean_or_final_v1"
    prompt_version: str = Field(default="affordrank-guide-v1", min_length=1, max_length=200)
    mock_enabled: bool = False
    max_concurrency: int = Field(default=1, ge=1, le=4)

    @model_validator(mode="after")
    def supported_quantization(self):
        if self.load_in_4bit and self.precision == "float32":
            raise ValueError("4-bit compute precision must be bf16 or float16")
        return self

    def public_snapshot(self, *, model_version: str | None = None) -> dict:
        return {
            "evaluator": "affordrank",
            "model_name": self.adapter_dir.name if self.adapter_dir else self.model_dir.name,
            "model_version": model_version,
            "device": self.device,
            "cuda_device_index": self.cuda_device_index,
            "hardware_profile": self.hardware_profile,
            "precision": self.precision,
            "load_in_4bit": self.load_in_4bit,
            "unsafe_threshold": self.unsafe_threshold,
            "max_input_tokens": self.max_input_tokens,
            "allow_response_fallback": self.allow_response_fallback,
            "context_mode": self.context_mode,
            "aggregation": self.aggregation,
            "prompt_version": self.prompt_version,
            "mock_enabled": self.mock_enabled,
            "max_concurrency": self.max_concurrency,
        }
