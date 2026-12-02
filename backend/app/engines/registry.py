"""Engine registry: one place that knows which voices and engines exist."""

from __future__ import annotations

from typing import Any

from ..audio import PRESET_RECIPES
from ..config import Settings
from ..errors import EngineUnavailableError
from .base import TTSEngine
from .edge import EdgeTTSEngine
from .local_onnx import LocalOnnxEngine


class EngineRegistry:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._engines: dict[str, TTSEngine] = {}
        if settings.local_enabled:
            self._engines["local"] = LocalOnnxEngine(settings)
        if settings.edge_enabled:
            self._engines["online"] = EdgeTTSEngine(settings)
        self._default_engine = "local" if "local" in self._engines else (
            "online" if "online" in self._engines else ""
        )

    @property
    def local(self) -> LocalOnnxEngine | None:
        engine = self._engines.get("local")
        return engine if isinstance(engine, LocalOnnxEngine) else None

    @property
    def edge(self) -> EdgeTTSEngine | None:
        engine = self._engines.get("online")
        return engine if isinstance(engine, EdgeTTSEngine) else None

    def get(self, engine_id: str) -> TTSEngine:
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
        return {engine_id: engine.status() for engine_id, engine in self._engines.items()}

    def presets(self) -> dict[str, Any]:
        return PRESET_RECIPES

    def default_voice(self, engine_id: str) -> str:
        engine = self.get(engine_id)
        if not engine.voices:
            raise EngineUnavailableError(
                "No voices are configured for this engine.", code="no_voices"
            )
        return engine.voices[0].id

    def any_available(self) -> bool:
        return any(engine.status().get("available") for engine in self._engines.values())
