"""Shared test fixtures and test-only engines."""

from __future__ import annotations

import math
import wave
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.audio import PRESET_RECIPES
from app.config import Settings
from app.engines.base import RawAudio, TTSEngine, VoiceOption
from app.errors import EngineFailureError
from app.main import create_app


def make_settings(tmp_path: Path, **overrides: Any) -> Settings:
    defaults: dict[str, Any] = {
        "output_dir": tmp_path / "outputs",
        "model_dir": tmp_path / "models",
        "edge_enabled": False,
        "local_enabled": True,
        "rate_limit_per_minute": 0,
        "max_text_length": 100,
        "max_output_files": 20,
        "output_retention_hours": 48,
        "log_level": "WARNING",
        "environment": "test",
        "api_key": "",
    }
    defaults.update(overrides)
    return Settings(**defaults)


class ToneEngine(TTSEngine):
    """Test-only engine that writes a short sine wave, never used in production."""

    id = "local"
    label = "Test tone engine"
    mode = "local"

    def __init__(self) -> None:
        self._voices = [
            VoiceOption(
                id="test-female",
                label="Test female",
                gender="female",
                description="Test voice",
                sample_rate=22_050,
            )
        ]

    @property
    def voices(self) -> list[VoiceOption]:
        return self._voices

    def status(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "enabled": True,
            "available": True,
            "downloaded": True,
            "loaded": True,
            "note": "Test engine",
        }

    async def synthesize(
        self,
        *,
        text: str,
        voice_id: str,
        destination: Path,
        request_id: str,
    ) -> RawAudio:
        sample_rate = 22_050
        duration = 0.6
        samples = int(sample_rate * duration)
        t = np.arange(samples, dtype=np.float32) / sample_rate
        waveform = (0.2 * np.sin(2 * math.pi * 220 * t)).astype(np.float32)
        pcm = (waveform * 32767).astype(np.int16)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(destination), "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(sample_rate)
            handle.writeframes(pcm.tobytes())
        return RawAudio(
            path=destination,
            sample_rate=sample_rate,
            format="wav",
            warnings=[],
            metadata={"provider": "test"},
        )


class FailingOnlineEngine(TTSEngine):
    id = "online"
    label = "Failing online engine"
    mode = "online"

    @property
    def voices(self) -> list[VoiceOption]:
        return [
            VoiceOption(
                id="online-male",
                label="Online male",
                gender="male",
                description="Test online voice",
                sample_rate=24_000,
            )
        ]

    def status(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "enabled": True,
            "available": True,
            "installed": True,
            "note": "Test online engine",
        }

    async def synthesize(
        self,
        *,
        text: str,
        voice_id: str,
        destination: Path,
        request_id: str,
    ) -> RawAudio:
        raise EngineFailureError(
            "Online speech generation failed. The service is unavailable. "
            "Try again or switch to the local engine.",
            code="online_failure",
            details={"test": True},
        )


class StubRegistry:
    def __init__(self, engines: list[TTSEngine]) -> None:
        self._engines = {engine.id: engine for engine in engines}
        self.local = next(
            (engine for engine in engines if engine.id == "local"), None
        )
        self.edge = next(
            (engine for engine in engines if engine.id == "online"), None
        )

    def get(self, engine_id: str) -> TTSEngine:
        from app.errors import EngineUnavailableError

        engine = self._engines.get(engine_id)
        if engine is None:
            raise EngineUnavailableError(
                f"Unknown or disabled engine {engine_id!r}.",
                code="unknown_engine",
                details={"available_engines": sorted(self._engines)},
            )
        return engine

    def descriptors(self) -> list[dict[str, Any]]:
        return [engine.descriptor() for engine in self._engines.values()]

    def statuses(self) -> dict[str, Any]:
        return {key: engine.status() for key, engine in self._engines.items()}

    def presets(self) -> dict[str, Any]:
        return PRESET_RECIPES

    def default_voice(self, engine_id: str) -> str:
        return self.get(engine_id).voices[0].id

    def any_available(self) -> bool:
        return any(engine.status().get("available") for engine in self._engines.values())


@pytest.fixture()
def tone_client(tmp_path: Path):
    settings = make_settings(tmp_path)
    app = create_app(settings, registry=StubRegistry([ToneEngine()]))
    with TestClient(app) as client:
        yield client, settings


@pytest.fixture()
def online_failure_client(tmp_path: Path):
    settings = make_settings(tmp_path)
    app = create_app(
        settings, registry=StubRegistry([ToneEngine(), FailingOnlineEngine()])
    )
    with TestClient(app) as client:
        yield client, settings
