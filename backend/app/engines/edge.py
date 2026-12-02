"""Optional online Khmer voices through Microsoft Edge's TTS endpoint."""

from __future__ import annotations

import asyncio
import importlib.util
import time
from pathlib import Path
from typing import Any

from ..config import Settings
from ..errors import (
    EngineFailureError,
    EngineUnavailableError,
    UnsupportedVoiceError,
)
from .base import RawAudio, TTSEngine, VoiceOption


class EdgeTTSEngine(TTSEngine):
    id = "online"
    label = "Edge TTS (online)"
    mode = "online"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._voices = [
            VoiceOption(
                id="km-KH-PisethNeural",
                label="Piseth (online male)",
                gender="male",
                description=(
                    "Microsoft Edge neural Khmer male voice. Requires internet and the "
                    "third-party Edge TTS endpoint."
                ),
                sample_rate=24_000,
            ),
            VoiceOption(
                id="km-KH-SreymomNeural",
                label="Sreymom (online female)",
                gender="female",
                description=(
                    "Microsoft Edge neural Khmer female voice. Requires internet and the "
                    "third-party Edge TTS endpoint."
                ),
                sample_rate=24_000,
            ),
        ]

    @property
    def voices(self) -> list[VoiceOption]:
        return list(self._voices)

    def _installed(self) -> bool:
        return importlib.util.find_spec("edge_tts") is not None

    def status(self) -> dict[str, Any]:
        installed = self._installed()
        available = installed and self.settings.edge_enabled
        note = (
            "Online engine. It needs internet access and uses Microsoft Edge's TTS "
            "service through the unofficial edge-tts package. It is free but not "
            "guaranteed, may be rate-limited or blocked, and sends text to a third party."
        )
        if not self.settings.edge_enabled:
            note = "The online engine is disabled by configuration."
        elif not installed:
            note = "The edge-tts package is not installed. Install backend requirements."
        return {
            "id": self.id,
            "enabled": self.settings.edge_enabled,
            "available": available,
            "installed": installed,
            "voices_verified": True,
            "provider": "Microsoft Edge TTS (unofficial)",
            "note": note,
        }

    async def synthesize(
        self,
        *,
        text: str,
        voice_id: str,
        destination: Path,
        request_id: str,
    ) -> RawAudio:
        if not self.settings.edge_enabled:
            raise EngineUnavailableError(
                "The online Edge TTS engine is disabled by configuration.",
                code="online_disabled",
            )
        if not self._installed():
            raise EngineUnavailableError(
                "The edge-tts package is not installed on the backend.",
                code="online_not_installed",
            )
        voice = self.get_voice(voice_id)
        if voice.id not in {item.id for item in self._voices}:
            raise UnsupportedVoiceError(f"Unknown online voice: {voice.id}")

        try:
            import edge_tts
        except ImportError as exc:  # pragma: no cover - guarded above
            raise EngineUnavailableError(
                "edge-tts could not be imported.", code="online_not_installed"
            ) from exc

        destination.parent.mkdir(parents=True, exist_ok=True)
        started = time.perf_counter()
        try:
            async with asyncio.timeout(90):
                communicate = edge_tts.Communicate(text, voice.id)
                await communicate.save(str(destination))
        except TimeoutError as exc:
            raise EngineFailureError(
                "The online speech service did not respond in time. "
                "Check your internet connection or switch to the local engine.",
                code="online_timeout",
            ) from exc
        except Exception as exc:  # noqa: BLE001
            message = str(exc) or type(exc).__name__
            raise EngineFailureError(
                "Online speech generation failed. The Edge TTS service may be "
                "unavailable, blocked, or rate-limited. Try again or use the local engine.",
                code="online_failure",
                details={
                    "error": message[:500],
                    "voice": voice.id,
                    "request_id": request_id,
                    "hint": "Local generation works offline and does not depend on Microsoft.",
                },
            ) from exc

        if not destination.is_file() or destination.stat().st_size < 1_024:
            raise EngineFailureError(
                "The online service returned no usable audio.",
                code="online_empty_audio",
            )

        return RawAudio(
            path=destination,
            sample_rate=24_000,
            format="mp3",
            warnings=["Online audio was generated by a third-party service."],
            metadata={
                "provider": "Microsoft Edge TTS",
                "voice_label": voice.label,
                "elapsed_ms": int((time.perf_counter() - started) * 1000),
            },
        )
