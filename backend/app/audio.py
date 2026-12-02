"""FFmpeg discovery, effect recipes, audio rendering, and validation."""

from __future__ import annotations

import json
import shutil
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .config import Settings
from .errors import AudioProcessingError

PRESET_RECIPES: dict[str, dict[str, Any]] = {
    "natural": {
        "label": "Natural",
        "speed": 1.0,
        "pitch": 1.0,
        "volume": 1.0,
        "description": "The voice as the model produced it.",
    },
    "high": {
        "label": "High-pitched",
        "speed": 1.05,
        "pitch": 1.30,
        "volume": 1.0,
        "description": "Raises pitch and slightly increases speed.",
    },
    "deep": {
        "label": "Deep",
        "speed": 0.95,
        "pitch": 0.75,
        "volume": 1.05,
        "description": "Lowers pitch for a heavier, slower delivery.",
    },
    "robot": {
        "label": "Robot",
        "speed": 1.0,
        "pitch": 0.95,
        "volume": 1.0,
        "description": "Adds bit-crush and tremolo texture. The speaker is unchanged.",
    },
    "fast": {
        "label": "Fast",
        "speed": 1.50,
        "pitch": 1.0,
        "volume": 1.0,
        "description": "Speeds up speech without raising pitch.",
    },
    "slow": {
        "label": "Slow",
        "speed": 0.70,
        "pitch": 0.95,
        "volume": 1.0,
        "description": "Slows speech down for careful listening.",
    },
    "meme": {
        "label": "Meme Voice",
        "speed": 1.15,
        "pitch": 1.25,
        "volume": 1.0,
        "description": "High-pitched cartoon/bouncy meme voice with playful texture.",
    },
    "custom": {
        "label": "Custom",
        "speed": 1.0,
        "pitch": 1.0,
        "volume": 1.0,
        "description": "Use the speed, pitch, and volume sliders exactly as set.",
    },
}

ROBOT_FILTER = "acrusher=bits=8:mix=0.35:mode=log,tremolo=f=32:d=0.55"
MEME_FILTER = "acrusher=bits=6:mix=0.25:mode=lin,tremolo=f=24:d=0.4"


@dataclass(slots=True)
class AudioInfo:
    duration_sec: float
    sample_rate: int
    channels: int
    codec: str
    size_bytes: int


def resolve_ffmpeg(settings: Settings) -> str | None:
    if settings.ffmpeg_path:
        candidate = Path(settings.ffmpeg_path).expanduser()
        if candidate.is_file():
            return str(candidate)
        found = shutil.which(settings.ffmpeg_path)
        if found:
            return found
    return shutil.which("ffmpeg")


def resolve_ffprobe(settings: Settings) -> str | None:
    if settings.ffprobe_path:
        candidate = Path(settings.ffprobe_path).expanduser()
        if candidate.is_file():
            return str(candidate)
        found = shutil.which(settings.ffprobe_path)
        if found:
            return found
    ffmpeg = resolve_ffmpeg(settings)
    if ffmpeg:
        sibling = Path(ffmpeg).with_name("ffprobe.exe" if Path(ffmpeg).suffix else "ffprobe")
        if sibling.is_file():
            return str(sibling)
    return shutil.which("ffprobe")


def ffmpeg_available(settings: Settings) -> bool:
    return resolve_ffmpeg(settings) is not None


def build_filter_chain(
    *,
    sample_rate: int,
    speed: float,
    pitch: float,
    volume: float,
    preset: str,
    intensity: float = 0.5,
) -> str:
    filters: list[str] = []

    # Pitch shifting: resample to change pitch+speed, then restore the original
    # duration with atempo. This is a signal effect, not a different speaker.
    if abs(pitch - 1.0) > 0.001:
        shifted_rate = max(4000, int(round(sample_rate * pitch)))
        filters.append(f"asetrate={shifted_rate}")
        filters.append(f"aresample={sample_rate}")
        filters.append(f"atempo={1.0 / pitch:.6f}")

    if abs(speed - 1.0) > 0.001:
        filters.append(f"atempo={speed:.6f}")

    if preset == "robot":
        filters.append(ROBOT_FILTER)
    elif preset == "meme":
        # Bouncy cartoon/meme texture scaled by intensity (0.0-1.0)
        mix = max(0.1, min(0.6, 0.15 + 0.25 * intensity))
        depth = max(0.2, min(0.7, 0.25 + 0.35 * intensity))
        tremolo = f"tremolo=f={18 + int(12 * intensity)}:d={depth:.3f}"
        crush = f"acrusher=bits={max(4, int(8 - 3 * intensity))}:mix={mix:.3f}:mode=lin"
        filters.append(f"{crush},{tremolo}")

    if abs(volume - 1.0) > 0.001:
        filters.append(f"volume={volume:.4f}")

    return ",".join(filters)


def render_audio(
    settings: Settings,
    *,
    source: Path,
    destination: Path,
    audio_format: str,
    sample_rate: int,
    speed: float,
    pitch: float,
    volume: float,
    preset: str,
    intensity: float = 0.5,
) -> None:
    ffmpeg = resolve_ffmpeg(settings)
    if not ffmpeg:
        raise AudioProcessingError(
            "FFmpeg was not found, so the audio cannot be processed or exported. "
            "Install FFmpeg or set FFMPEG_PATH in .env.",
            code="ffmpeg_missing",
            details={"hint": "Run scripts/check-prerequisites.ps1 or install FFmpeg."},
        )

    filter_chain = build_filter_chain(
        sample_rate=sample_rate,
        speed=speed,
        pitch=pitch,
        volume=volume,
        preset=preset,
        intensity=intensity,
    )

    command = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", str(source)]
    if filter_chain:
        command += ["-af", filter_chain]
    command += ["-vn"]
    if audio_format == "mp3":
        command += ["-c:a", "libmp3lame", "-q:a", "2"]
    else:
        command += ["-c:a", "pcm_s16le"]
    command.append(str(destination))

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise AudioProcessingError(
            "Audio processing timed out. Try shorter text.",
            code="audio_timeout",
        ) from exc
    except OSError as exc:
        raise AudioProcessingError(
            f"Could not start FFmpeg: {exc}",
            code="ffmpeg_not_startable",
        ) from exc

    if result.returncode != 0:
        detail = (result.stderr or "").strip().splitlines()
        message = detail[-1] if detail else f"FFmpeg exited with code {result.returncode}."
        raise AudioProcessingError(
            f"Audio processing failed: {message}",
            code="ffmpeg_failed",
            details={"stderr_tail": detail[-5:]},
        )

    if not destination.is_file() or destination.stat().st_size < 128:
        raise AudioProcessingError(
            "Audio processing produced an empty file.",
            code="empty_audio",
        )


def probe_audio(settings: Settings, path: Path) -> AudioInfo:
    if not path.is_file() or path.stat().st_size == 0:
        raise AudioProcessingError("Generated audio file is missing or empty.", code="empty_audio")

    ffprobe = resolve_ffprobe(settings)
    if ffprobe:
        command = [
            ffprobe,
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=sample_rate,channels,codec_name",
            "-of",
            "json",
            str(path),
        ]
        try:
            result = subprocess.run(
                command, capture_output=True, text=True, timeout=30, check=False
            )
        except (OSError, subprocess.TimeoutExpired):
            result = None
        if result and result.returncode == 0:
            try:
                payload = json.loads(result.stdout or "{}")
                stream = (payload.get("streams") or [{}])[0]
                duration = float((payload.get("format") or {}).get("duration") or 0.0)
                info = AudioInfo(
                    duration_sec=duration,
                    sample_rate=int(stream.get("sample_rate") or 0),
                    channels=int(stream.get("channels") or 0),
                    codec=str(stream.get("codec_name") or "unknown"),
                    size_bytes=path.stat().st_size,
                )
                if info.duration_sec > 0:
                    return info
            except (ValueError, TypeError, IndexError):
                pass

    # WAV fallback using the standard library, useful when ffprobe is absent.
    if path.suffix.lower() == ".wav":
        try:
            with wave.open(str(path), "rb") as handle:
                frames = handle.getnframes()
                rate = handle.getframerate()
                return AudioInfo(
                    duration_sec=frames / float(rate) if rate else 0.0,
                    sample_rate=rate,
                    channels=handle.getnchannels(),
                    codec="pcm_s16le",
                    size_bytes=path.stat().st_size,
                )
        except (wave.Error, EOFError) as exc:
            raise AudioProcessingError(
                "Generated WAV file is not readable.", code="invalid_audio"
            ) from exc

    raise AudioProcessingError(
        "Could not validate the generated audio file.", code="invalid_audio"
    )
