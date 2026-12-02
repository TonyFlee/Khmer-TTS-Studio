"""Real local model integration tests.

These tests are skipped when the model has not been downloaded. They do not use
mock audio: they load the actual ONNX model and inspect the generated WAV.
"""

from __future__ import annotations

import asyncio
import shutil
import wave
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.engines.local_onnx import LocalOnnxEngine
from app.engines.registry import EngineRegistry
from app.errors import TextValidationError
from app.main import create_app
from tests.conftest import make_settings

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = PROJECT_ROOT / "models" / "khmer-tts-female-v2"
MODEL_AVAILABLE = (MODEL_DIR / "khmer_tts_v3.onnx").is_file() and (
    MODEL_DIR / "tts_meta.json"
).is_file()
pytestmark = pytest.mark.skipif(
    not MODEL_AVAILABLE, reason="Local Khmer ONNX model is not downloaded"
)

KHMER_TEXT = "សួស្តី! ខ្ញុំស្រឡាញ់ភាសាខ្មែរ។"


def test_local_engine_generates_valid_wav(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, model_dir=MODEL_DIR)
    engine = LocalOnnxEngine(settings)
    assert engine.status()["available"] is True
    destination = tmp_path / "local.wav"
    raw = asyncio.run(
        engine.synthesize(
            text=KHMER_TEXT,
            voice_id="km-female-local",
            destination=destination,
            request_id="test-request",
        )
    )
    assert raw.sample_rate == 22_050
    assert destination.is_file()
    with wave.open(str(destination), "rb") as handle:
        frames = handle.getnframes()
        rate = handle.getframerate()
        assert handle.getnchannels() == 1
        assert handle.getsampwidth() == 2
    assert frames / rate > 0.5
    assert destination.stat().st_size > 10_000


def test_local_engine_rejects_unsupported_khmer_codepoint(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, model_dir=MODEL_DIR)
    engine = LocalOnnxEngine(settings)
    engine.load()
    with pytest.raises(TextValidationError) as exc:
        engine._tokenize("សួស្តី\u19e0")  # Khmer symbol outside the model vocabulary
    assert exc.value.code == "unsupported_characters"


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="FFmpeg not installed")
def test_real_model_end_to_end(tmp_path: Path) -> None:
    settings = make_settings(
        tmp_path,
        model_dir=MODEL_DIR,
        max_text_length=200,
    )
    registry = EngineRegistry(settings)
    app = create_app(settings, registry=registry)
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.json()["offline_ready"] is True
        response = client.post(
            "/api/tts/generate",
            json={
                "text": KHMER_TEXT,
                "engine": "local",
                "voice": "km-female-local",
                "preset": "natural",
                "format": "wav",
            },
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["duration_sec"] > 0.5
        audio = client.get(body["audio_url"])
        assert audio.status_code == 200
        assert audio.content[:4] == b"RIFF"
        assert len(audio.content) > 10_000
