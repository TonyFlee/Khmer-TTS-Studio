"""FFmpeg filter and validation tests."""

from __future__ import annotations

import math
import shutil
import wave
from pathlib import Path

import numpy as np
import pytest

from app.audio import build_filter_chain, ffmpeg_available, probe_audio, render_audio
from tests.conftest import make_settings


def test_natural_filter_chain_is_empty() -> None:
    assert (
        build_filter_chain(
            sample_rate=22_050, speed=1.0, pitch=1.0, volume=1.0, preset="natural"
        )
        == ""
    )


def test_pitch_and_speed_build_expected_filters() -> None:
    chain = build_filter_chain(
        sample_rate=22_050, speed=1.25, pitch=0.8, volume=1.2, preset="natural"
    )
    assert "asetrate=17640" in chain
    assert "aresample=22050" in chain
    assert "atempo=1.250000" in chain
    assert "atempo=1.250000" in chain  # one pitch correction, one speed
    assert "volume=1.2000" in chain


def test_robot_preset_adds_texture() -> None:
    chain = build_filter_chain(
        sample_rate=22_050, speed=1.0, pitch=1.0, volume=1.0, preset="robot"
    )
    assert "acrusher" in chain
    assert "tremolo" in chain


def _write_tone(path: Path, sample_rate: int = 22_050, duration: float = 0.5) -> None:
    samples = int(sample_rate * duration)
    t = np.arange(samples, dtype=np.float32) / sample_rate
    pcm = (0.2 * np.sin(2 * math.pi * 220 * t) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        handle.writeframes(pcm.tobytes())


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="FFmpeg not installed")
def test_render_wav_with_effects(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    source = tmp_path / "source.wav"
    destination = tmp_path / "output.wav"
    _write_tone(source)
    render_audio(
        settings,
        source=source,
        destination=destination,
        audio_format="wav",
        sample_rate=22_050,
        speed=1.1,
        pitch=0.9,
        volume=1.0,
        preset="robot",
    )
    info = probe_audio(settings, destination)
    assert info.duration_sec > 0.2
    assert info.sample_rate == 22_050
    assert info.channels == 1
    assert destination.stat().st_size > 1_000


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="FFmpeg not installed")
def test_render_mp3(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    source = tmp_path / "source.wav"
    destination = tmp_path / "output.mp3"
    _write_tone(source)
    render_audio(
        settings,
        source=source,
        destination=destination,
        audio_format="mp3",
        sample_rate=22_050,
        speed=1.0,
        pitch=1.0,
        volume=1.0,
        preset="natural",
    )
    info = probe_audio(settings, destination)
    assert info.duration_sec > 0.2
    assert info.codec == "mp3"


def test_ffmpeg_available_is_boolean(tmp_path: Path) -> None:
    assert isinstance(ffmpeg_available(make_settings(tmp_path)), bool)
