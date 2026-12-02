"""Generation orchestration: validation, engine call, effects, and persistence."""

from __future__ import annotations

import asyncio
import logging
import math
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..audio import PRESET_RECIPES, ffmpeg_available, probe_audio, render_audio
from ..config import Settings
from ..engines.registry import EngineRegistry
from ..errors import (
    AudioProcessingError,
    EngineUnavailableError,
    TextValidationError,
)
from ..schemas import GenerateRequest
from ..storage import AudioStorage
from ..text_utils import truncate_preview, validate_and_normalize

logger = logging.getLogger(__name__)


class TTSService:
    def __init__(
        self, settings: Settings, registry: EngineRegistry, storage: AudioStorage
    ) -> None:
        self.settings = settings
        self.registry = registry
        self.storage = storage
        self.semaphore = asyncio.Semaphore(max(1, settings.max_concurrent_generations))

    def _effective_params(
        self, request: GenerateRequest
    ) -> tuple[float, float, float, float]:
        recipe = PRESET_RECIPES.get(request.preset) or PRESET_RECIPES["natural"]
        speed = request.speed if request.speed is not None else float(recipe["speed"])
        pitch = request.pitch if request.pitch is not None else float(recipe["pitch"])
        volume = request.volume if request.volume is not None else float(recipe["volume"])
        intensity = (
            request.intensity
            if getattr(request, "intensity", None) is not None
            else (0.7 if request.preset == "meme" else 0.5)
        )
        intensity = max(0.0, min(1.0, float(intensity)))
        return speed, pitch, volume, intensity

    async def generate(self, request: GenerateRequest) -> dict[str, Any]:
        started = time.perf_counter()
        engine = self.registry.get(request.engine)
        engine_status = engine.status()
        if not engine_status.get("available"):
            note = engine_status.get("note") or "This engine is not available."
            raise EngineUnavailableError(
                note,
                code="engine_not_ready",
                details={
                    "engine": engine.id,
                    "downloaded": engine_status.get("downloaded"),
                    "installed": engine_status.get("installed"),
                },
            )

        voice = engine.get_voice(request.voice)
        normalized = validate_and_normalize(
            request.text,
            max_length=self.settings.max_text_length,
        )
        speed, pitch, volume, intensity = self._effective_params(request)
        if not all(math.isfinite(value) for value in (speed, pitch, volume, intensity)):
            raise TextValidationError(
                "Speed, pitch, volume, and intensity must be finite numbers.",
                code="invalid_parameters",
            )
        if not ffmpeg_available(self.settings):
            raise AudioProcessingError(
                "FFmpeg is required to render speed, pitch, volume, and MP3 export. "
                "Install FFmpeg and set FFMPEG_PATH in .env if it is not on PATH.",
                code="ffmpeg_missing",
            )

        request_id = self.storage.new_id()
        temp_dir = self.storage.create_temp_dir(request_id)
        logger.info(
            "Generating speech engine=%s voice=%s chars=%d preset=%s format=%s id=%s",
            engine.id,
            voice.id,
            len(normalized.text),
            request.preset,
            request.format,
            request_id,
        )

        try:
            async with self.semaphore:
                raw = await engine.synthesize(
                    text=normalized.text,
                    voice_id=voice.id,
                    destination=temp_dir / f"raw.{engine.id}.{'wav' if engine.mode == 'local' else 'mp3'}",
                    request_id=request_id,
                )
                encoded = temp_dir / f"final.{request.format}"
                await asyncio.to_thread(
                    render_audio,
                    self.settings,
                    source=raw.path,
                    destination=encoded,
                    audio_format=request.format,
                    sample_rate=raw.sample_rate,
                    speed=speed,
                    pitch=pitch,
                    volume=volume,
                    preset=request.preset,
                    intensity=intensity,
                )
                info = await asyncio.to_thread(probe_audio, self.settings, encoded)
                if info.duration_sec < 0.15:
                    raise AudioProcessingError(
                        "Generated audio was too short to play. Add more text and try again.",
                        code="audio_too_short",
                    )

                created_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
                warnings = list(dict.fromkeys([*normalized.warnings, *raw.warnings]))
                if engine.mode == "online":
                    warnings.append(
                        "This audio came from an online service. Local generation does not "
                        "send text to a third party."
                    )
                record: dict[str, Any] = {
                    "id": request_id,
                    "engine": engine.id,
                    "engine_label": engine.label,
                    "voice": voice.id,
                    "voice_label": voice.label,
                    "format": request.format,
                    "mime_type": "audio/mpeg" if request.format == "mp3" else "audio/wav",
                    "duration_sec": round(info.duration_sec, 3),
                    "size_bytes": info.size_bytes,
                    "sample_rate": info.sample_rate or raw.sample_rate,
                    "text_preview": truncate_preview(normalized.text),
                    "text_length": len(normalized.text),
                    "preset": request.preset,
                    "speed": round(speed, 3),
                    "pitch": round(pitch, 3),
                    "volume": round(volume, 3),
                    "warnings": warnings,
                    "effect_note": (
                        "Speed, pitch, volume, and the robot texture are audio effects. "
                        "They do not create a new speaker identity."
                    ),
                    "created_at": created_at,
                    "elapsed_sec": round(time.perf_counter() - started, 3),
                    "metadata": {
                        **raw.metadata,
                        "normalized_length": normalized.normalized_length,
                        "khmer_characters": normalized.khmer_characters,
                        "codec": info.codec,
                    },
                }
                stored = await asyncio.to_thread(self.storage.persist, encoded, record)
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

        await asyncio.to_thread(self.storage.cleanup)
        stored["audio_url"] = f"/api/tts/audio/{request_id}"
        stored["download_url"] = f"/api/tts/audio/{request_id}?download=1"
        logger.info(
            "Generated id=%s duration=%.2fs elapsed=%.2fs",
            request_id,
            stored["duration_sec"],
            stored["elapsed_sec"],
        )
        return stored

    def history(self, limit: int = 20) -> list[dict[str, Any]]:
        items = self.storage.list_recent(limit)
        for item in items:
            item["audio_url"] = f"/api/tts/audio/{item['id']}"
            item["download_url"] = f"/api/tts/audio/{item['id']}?download=1"
        return items
