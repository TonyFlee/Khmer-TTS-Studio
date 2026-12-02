"""Backend API contract and failure-mode tests."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.engines.registry import EngineRegistry
from app.main import create_app
from tests.conftest import (
    FailingOnlineEngine,
    StubRegistry,
    ToneEngine,
    make_settings,
)

KHMER_TEXT = "សួស្តី! នេះជាការសាកល្បង។"
NEEDS_FFMPEG = pytest.mark.skipif(
    shutil.which("ffmpeg") is None, reason="FFmpeg not installed"
)


def test_health_reports_engines_and_ffmpeg(tone_client) -> None:
    client, _ = tone_client
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] in {"ok", "degraded"}
    assert "local" in body["engines"]
    assert "ffmpeg" in body
    assert "model" in body


def test_voices_lists_engines_voices_and_presets(tone_client) -> None:
    client, _ = tone_client
    response = client.get("/voices")
    assert response.status_code == 200
    body = response.json()
    assert body["engines"][0]["id"] == "local"
    assert body["engines"][0]["voices"][0]["id"] == "test-female"
    assert "robot" in body["presets"]
    assert "ffmpeg" in body["engines"][0]["supports"]["note"].lower()


def test_models_status(tone_client) -> None:
    client, _ = tone_client
    response = client.get("/api/models/status")
    assert response.status_code == 200
    assert response.json()["local"]["available"] is True


@NEEDS_FFMPEG
def test_generate_wav_and_retrieve_audio(tone_client) -> None:
    client, _ = tone_client
    response = client.post(
        "/api/tts/generate",
        json={
            "text": KHMER_TEXT,
            "engine": "local",
            "voice": "test-female",
            "preset": "natural",
            "speed": 1.0,
            "pitch": 1.0,
            "volume": 1.0,
            "format": "wav",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["format"] == "wav"
    assert body["mime_type"] == "audio/wav"
    assert body["duration_sec"] > 0.1
    assert body["text_length"] == len(KHMER_TEXT)
    assert body["audio_url"].startswith("/api/tts/audio/")

    audio = client.get(body["audio_url"])
    assert audio.status_code == 200
    assert audio.headers["content-type"].startswith("audio/wav")
    assert audio.content[:4] == b"RIFF"
    assert len(audio.content) > 1_000

    download = client.get(body["download_url"])
    assert download.status_code == 200
    assert "attachment" in download.headers["content-disposition"]

    history = client.get("/api/tts/history")
    assert history.status_code == 200
    assert history.json()["count"] >= 1
    assert history.json()["items"][0]["id"] == body["id"]

    deleted = client.delete(f"/api/tts/audio/{body['id']}")
    assert deleted.status_code == 200
    missing = client.get(body["audio_url"])
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "audio_not_found"


@NEEDS_FFMPEG
def test_generate_mp3_with_effects(tone_client) -> None:
    client, _ = tone_client
    response = client.post(
        "/api/tts/generate",
        json={
            "text": KHMER_TEXT,
            "engine": "local",
            "preset": "robot",
            "format": "mp3",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["format"] == "mp3"
    assert body["mime_type"] == "audio/mpeg"
    assert body["preset"] == "robot"
    assert body["metadata"]["provider"] == "test"
    audio = client.get(body["audio_url"])
    assert audio.status_code == 200
    assert len(audio.content) > 1_000


def test_empty_text_is_rejected(tone_client) -> None:
    client, _ = tone_client
    response = client.post("/api/tts/generate", json={"text": "   ", "engine": "local"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "empty_text"


def test_non_khmer_text_is_rejected(tone_client) -> None:
    client, _ = tone_client
    response = client.post(
        "/api/tts/generate", json={"text": "Hello, world!", "engine": "local"}
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "not_khmer"


def test_long_text_is_rejected(tone_client) -> None:
    client, settings = tone_client
    response = client.post(
        "/api/tts/generate",
        json={"text": "ក" * (settings.max_text_length + 1), "engine": "local"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "text_too_long"


def test_unsupported_voice_is_rejected(tone_client) -> None:
    client, _ = tone_client
    response = client.post(
        "/api/tts/generate",
        json={"text": KHMER_TEXT, "engine": "local", "voice": "missing-voice"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "unsupported_voice"
    assert "test-female" in response.json()["error"]["details"]["supported_voices"]


def test_unknown_engine_is_rejected(tone_client) -> None:
    client, _ = tone_client
    response = client.post(
        "/api/tts/generate", json={"text": KHMER_TEXT, "engine": "cloud-gpu"}
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "unknown_engine"


def test_invalid_request_field_returns_structured_error(tone_client) -> None:
    client, _ = tone_client
    response = client.post(
        "/api/tts/generate",
        json={"text": KHMER_TEXT, "engine": "local", "format": "ogg"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


@NEEDS_FFMPEG
def test_online_failure_returns_502(online_failure_client) -> None:
    client, _ = online_failure_client
    response = client.post(
        "/api/tts/generate",
        json={"text": KHMER_TEXT, "engine": "online", "voice": "online-male"},
    )
    assert response.status_code == 502
    body = response.json()
    assert body["error"]["code"] == "online_failure"
    assert "local" in body["error"]["message"].lower()


def test_missing_local_model_returns_503(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    registry = EngineRegistry(settings)
    app = create_app(settings, registry=registry)
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["offline_ready"] is False
        response = client.post(
            "/api/tts/generate", json={"text": KHMER_TEXT, "engine": "local"}
        )
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "engine_not_ready"
        assert "download" in response.json()["error"]["message"].lower()


def test_audio_id_validation(tone_client) -> None:
    client, _ = tone_client
    response = client.get("/api/tts/audio/not-a-valid-id")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "audio_not_found"


@NEEDS_FFMPEG
def test_api_key_protects_generation(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, api_key="test-secret")
    app = create_app(settings, registry=StubRegistry([ToneEngine()]))
    with TestClient(app) as client:
        denied = client.post(
            "/api/tts/generate", json={"text": KHMER_TEXT, "engine": "local"}
        )
        assert denied.status_code == 401
        wrong = client.post(
            "/api/tts/generate",
            json={"text": KHMER_TEXT, "engine": "local"},
            headers={"X-API-Key": "wrong"},
        )
        assert wrong.status_code == 401
        allowed = client.post(
            "/api/tts/generate",
            json={"text": KHMER_TEXT, "engine": "local"},
            headers={"X-API-Key": "test-secret"},
        )
        assert allowed.status_code == 200, allowed.text


@NEEDS_FFMPEG
def test_rate_limit(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, rate_limit_per_minute=1)
    app = create_app(settings, registry=StubRegistry([ToneEngine()]))
    with TestClient(app) as client:
        first = client.post(
            "/api/tts/generate", json={"text": KHMER_TEXT, "engine": "local"}
        )
        assert first.status_code == 200
        second = client.post(
            "/api/tts/generate", json={"text": KHMER_TEXT, "engine": "local"}
        )
        assert second.status_code == 429
        assert second.json()["error"]["code"] == "rate_limited"
        assert "Retry-After" in second.headers


@NEEDS_FFMPEG
def test_concurrent_requests_do_not_corrupt_output(tone_client) -> None:
    client, _ = tone_client
    import concurrent.futures

    payload = {
        "text": KHMER_TEXT,
        "engine": "local",
        "preset": "high",
        "format": "wav",
    }

    def generate():
        return client.post("/api/tts/generate", json=payload)

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: generate(), range(2)))
    ids = set()
    for response in responses:
        assert response.status_code == 200, response.text
        body = response.json()
        ids.add(body["id"])
        audio = client.get(body["audio_url"])
        assert audio.status_code == 200
        assert audio.content[:4] == b"RIFF"
    assert len(ids) == 2
