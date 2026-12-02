"""Shared application errors with stable machine-readable codes."""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    """An error that is safe to return to an API client."""

    def __init__(
        self,
        message: str,
        *,
        code: str,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}


class TextValidationError(AppError):
    def __init__(
        self,
        message: str,
        *,
        code: str = "invalid_text",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code=code, status_code=422, details=details)


class UnsupportedVoiceError(AppError):
    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message, code="unsupported_voice", status_code=422, details=details
        )


class EngineUnavailableError(AppError):
    def __init__(
        self,
        message: str,
        *,
        code: str = "engine_unavailable",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code=code, status_code=503, details=details)


class EngineFailureError(AppError):
    def __init__(
        self,
        message: str,
        *,
        code: str = "engine_failure",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code=code, status_code=502, details=details)


class AudioProcessingError(AppError):
    def __init__(
        self,
        message: str,
        *,
        code: str = "audio_processing_failed",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message, code=code, status_code=500, details=details)
