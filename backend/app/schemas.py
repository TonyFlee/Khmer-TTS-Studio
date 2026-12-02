"""Pydantic request and response models for the public API."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class GenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, description="Khmer Unicode text to synthesize")
    engine: str = Field(default="local", description="local or online")
    voice: str | None = Field(default=None, description="Voice id from GET /voices")
    preset: Literal[
        "natural",
        "high",
        "deep",
        "robot",
        "fast",
        "slow",
        "meme",
        "custom",
    ] = "natural"
    speed: float | None = Field(default=None, ge=0.5, le=2.0)
    pitch: float | None = Field(default=None, ge=0.5, le=2.0)
    volume: float | None = Field(default=None, ge=0.0, le=2.0)
    intensity: float | None = Field(default=None, ge=0.0, le=1.0)
    format: Literal["wav", "mp3"] = "wav"


class GenerateResponse(BaseModel):
    id: str
    engine: str
    engine_label: str
    voice: str
    voice_label: str
    format: str
    mime_type: str
    audio_url: str
    download_url: str
    duration_sec: float
    size_bytes: int
    sample_rate: int
    text_preview: str
    text_length: int
    preset: str
    speed: float
    pitch: float
    volume: float
    warnings: list[str]
    effect_note: str
    created_at: str
    elapsed_sec: float
    metadata: dict[str, Any] = Field(default_factory=dict)


class HistoryResponse(BaseModel):
    items: list[dict[str, Any]]
    count: int


class ErrorBody(BaseModel):
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    error: ErrorBody
