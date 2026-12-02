"""Application configuration loaded from environment variables and .env files."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _load_env() -> None:
    # A local .env in the project root is convenient for Windows development.
    # Values already present in the environment always win.
    load_dotenv(PROJECT_ROOT / ".env", override=False)
    load_dotenv(PROJECT_ROOT / "backend" / ".env", override=False)


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError as exc:  # pragma: no cover - defensive
        raise ValueError(f"{name} must be an integer, got {raw!r}") from exc


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw)
    except ValueError as exc:  # pragma: no cover - defensive
        raise ValueError(f"{name} must be a number, got {raw!r}") from exc


def _env_list(name: str, default: list[str]) -> list[str]:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return list(default)
    return [item.strip() for item in raw.split(",") if item.strip()]


def _resolve_path(raw: str, default: Path) -> Path:
    if not raw.strip():
        return default
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path.resolve()


@dataclass(slots=True)
class Settings:
    app_name: str = "Khmer TTS Studio"
    version: str = "1.0.0"
    environment: str = field(default_factory=lambda: os.getenv("APP_ENV", "development"))
    host: str = field(default_factory=lambda: os.getenv("HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: _env_int("PORT", 8000))

    project_root: Path = PROJECT_ROOT
    output_dir: Path = field(
        default_factory=lambda: _resolve_path(
            os.getenv("OUTPUT_DIR", ""), PROJECT_ROOT / "outputs"
        )
    )
    model_dir: Path = field(
        default_factory=lambda: _resolve_path(
            os.getenv("MODEL_DIR", ""),
            PROJECT_ROOT / "models" / "khmer-tts-female-v2",
        )
    )

    cors_origins: list[str] = field(
        default_factory=lambda: _env_list(
            "CORS_ORIGINS",
            [
                "http://localhost:3000",
                "http://127.0.0.1:3000",
            ],
        )
    )
    # Optional shared secret. When set, mutating /api/tts endpoints require
    # X-API-Key or Authorization: Bearer <key>.
    api_key: str = field(default_factory=lambda: os.getenv("APP_API_KEY", "").strip())
    rate_limit_per_minute: int = field(
        default_factory=lambda: _env_int("RATE_LIMIT_PER_MINUTE", 60)
    )
    trust_proxy_headers: bool = field(
        default_factory=lambda: _env_bool("TRUST_PROXY_HEADERS", False)
    )

    max_text_length: int = field(default_factory=lambda: _env_int("MAX_TEXT_LENGTH", 1000))
    max_concurrent_generations: int = field(
        default_factory=lambda: _env_int("MAX_CONCURRENT_GENERATIONS", 2)
    )
    output_retention_hours: int = field(
        default_factory=lambda: _env_int("OUTPUT_RETENTION_HOURS", 48)
    )
    max_output_files: int = field(default_factory=lambda: _env_int("MAX_OUTPUT_FILES", 200))

    ffmpeg_path: str = field(default_factory=lambda: os.getenv("FFMPEG_PATH", "").strip())
    ffprobe_path: str = field(default_factory=lambda: os.getenv("FFPROBE_PATH", "").strip())

    local_model_id: str = field(
        default_factory=lambda: os.getenv(
            "LOCAL_MODEL_ID", "sengtha/khmer-tts-female-v2"
        )
    )
    local_model_revision: str = field(
        default_factory=lambda: os.getenv(
            "LOCAL_MODEL_REVISION", "c6fde511a839c4f20cdce96e2a35735d493030d2"
        )
    )
    onnx_provider: str = field(
        default_factory=lambda: os.getenv("ONNX_PROVIDER", "auto").strip().lower()
    )
    local_enabled: bool = field(default_factory=lambda: _env_bool("LOCAL_ENGINE_ENABLED", True))
    edge_enabled: bool = field(default_factory=lambda: _env_bool("EDGE_ENGINE_ENABLED", True))

    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO").upper())

    def ensure_directories(self) -> None:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        (self.output_dir / "audio").mkdir(parents=True, exist_ok=True)
        (self.output_dir / "history").mkdir(parents=True, exist_ok=True)
        (self.output_dir / "tmp").mkdir(parents=True, exist_ok=True)


def get_settings() -> Settings:
    _load_env()
    return Settings()
