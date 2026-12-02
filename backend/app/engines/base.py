"""Engine interfaces shared by the local ONNX and online Edge TTS backends."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class VoiceOption:
    id: str
    label: str
    gender: str
    description: str
    sample_rate: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "label": self.label,
            "gender": self.gender,
            "description": self.description,
            "sample_rate": self.sample_rate,
        }


@dataclass(slots=True)
class RawAudio:
    path: Path
    sample_rate: int
    format: str
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


class TTSEngine(ABC):
    id: str
    label: str
    mode: str

    @property
    @abstractmethod
    def voices(self) -> list[VoiceOption]:
        raise NotImplementedError

    @abstractmethod
    def status(self) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def synthesize(
        self,
        *,
        text: str,
        voice_id: str,
        destination: Path,
        request_id: str,
    ) -> RawAudio:
        raise NotImplementedError

    def get_voice(self, voice_id: str | None) -> VoiceOption:
        from ..errors import UnsupportedVoiceError

        if voice_id is None:
            if not self.voices:
                raise UnsupportedVoiceError("This engine has no voices configured.")
            return self.voices[0]
        for voice in self.voices:
            if voice.id == voice_id:
                return voice
        raise UnsupportedVoiceError(
            f"Voice {voice_id!r} is not available for the {self.label} engine.",
            details={"supported_voices": [voice.id for voice in self.voices]},
        )

    def descriptor(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "label": self.label,
            "mode": self.mode,
            "available": bool(self.status().get("available")),
            "status": self.status(),
            "voices": [voice.to_dict() for voice in self.voices],
            "supports": {
                "speed": True,
                "pitch": True,
                "volume": True,
                "presets": [
                    "natural",
                    "high",
                    "deep",
                    "robot",
                    "fast",
                    "slow",
                    "custom",
                ],
                "note": (
                    "Speed, pitch, and volume are applied with FFmpeg after synthesis. "
                    "Pitch shifting changes the sound, not the model's speaker identity."
                ),
            },
        }
