"""FastAPI application for Khmer TTS Studio."""

from __future__ import annotations

import asyncio
import logging
import secrets
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .audio import PRESET_RECIPES, ffmpeg_available, resolve_ffmpeg
from .config import Settings, get_settings
from .engines.registry import EngineRegistry
from .errors import AppError
from .schemas import ErrorResponse, GenerateRequest, GenerateResponse, HistoryResponse
from .services.tts_service import TTSService
from .storage import AudioStorage

logger = logging.getLogger("khmer_tts")


class GenerationRateLimiter:
    """Small in-process limiter for the expensive generation endpoint.

    For multi-worker or multi-instance deployments use a shared limiter at the
    proxy layer; this protects a single local process.
    """

    def __init__(self, limit_per_minute: int) -> None:
        self.limit = max(0, limit_per_minute)
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._last_cleanup = time.monotonic()

    def check(self, key: str) -> int:
        if self.limit <= 0:
            return 0
        now = time.monotonic()
        window_start = now - 60.0
        events = self._events[key]
        while events and events[0] < window_start:
            events.popleft()
        if len(events) >= self.limit:
            retry_after = max(1, int(60.0 - (now - events[0])))
            return retry_after
        events.append(now)
        if now - self._last_cleanup > 300:
            for item_key in list(self._events):
                queue = self._events[item_key]
                while queue and queue[0] < window_start:
                    queue.popleft()
                if not queue:
                    self._events.pop(item_key, None)
            self._last_cleanup = now
        return 0


def _client_ip(request: Request, settings: Settings) -> str:
    if settings.trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()
    return request.client.host if request.client else "unknown"


def _error_response(
    status_code: int,
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "details": details or {}}},
        headers=headers,
    )


def create_app(
    settings: Settings | None = None,
    registry: EngineRegistry | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    settings.ensure_directories()
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    registry = registry or EngineRegistry(settings)
    storage = AudioStorage(settings)
    service = TTSService(settings, registry, storage)
    limiter = GenerationRateLimiter(settings.rate_limit_per_minute)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.started_at = time.time()
        removed = storage.cleanup()
        if removed["removed_audio"] or removed["removed_history"]:
            logger.info(
                "Startup cleanup removed %d audio and %d history files",
                removed["removed_audio"],
                removed["removed_history"],
            )
        local_status = registry.local.status() if registry.local else None
        logger.info(
            "Khmer TTS Studio API ready. Local model available=%s, ffmpeg=%s",
            bool(local_status and local_status.get("available")),
            ffmpeg_available(settings),
        )
        yield
        logger.info("Khmer TTS Studio API stopping")

    app = FastAPI(
        title="Khmer TTS Studio API",
        version=settings.version,
        description=(
            "Free Khmer text-to-speech API with a local offline ONNX engine and an "
            "optional online Edge TTS engine. Audio effects are applied with FFmpeg."
        ),
        lifespan=lifespan,
        contact={
            "name": "Khmer TTS Studio",
            "url": "https://github.com/",
        },
        license_info={
            "name": "Application code: MIT. Local model: CC-BY-SA-4.0.",
        },
    )
    app.state.settings = settings
    app.state.registry = registry
    app.state.storage = storage
    app.state.service = service
    app.state.limiter = limiter

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-API-Key", "Authorization"],
        expose_headers=["Content-Disposition"],
    )

    @app.middleware("http")
    async def limit_generation_requests(request: Request, call_next):
        if request.method == "POST" and request.url.path == "/api/tts/generate":
            retry_after = limiter.check(_client_ip(request, settings))
            if retry_after:
                return _error_response(
                    429,
                    "rate_limited",
                    f"Too many generation requests. Try again in {retry_after} seconds.",
                    {"retry_after": retry_after},
                    headers={"Retry-After": str(retry_after)},
                )
        return await call_next(request)

    async def require_api_key(request: Request) -> None:
        expected = settings.api_key
        if not expected:
            return
        supplied = request.headers.get("x-api-key", "")
        if not supplied:
            authorization = request.headers.get("authorization", "")
            if authorization.lower().startswith("bearer "):
                supplied = authorization[7:].strip()
        if not supplied or not secrets.compare_digest(supplied, expected):
            raise AppError(
                "A valid API key is required. Send X-API-Key or Authorization: Bearer <key>.",
                code="unauthorized",
                status_code=401,
            )

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError):  # noqa: ARG001
        return _error_response(
            exc.status_code, exc.code, exc.message, exc.details
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError):  # noqa: ARG001
        errors = []
        for item in exc.errors():
            errors.append(
                {
                    "location": ".".join(str(part) for part in item.get("loc", [])),
                    "message": item.get("msg", "Invalid value"),
                    "type": item.get("type", "value_error"),
                }
            )
        first = errors[0] if errors else {"message": "Invalid request"}
        return _error_response(
            422,
            "validation_error",
            f"Invalid request: {first.get('message')}",
            {"errors": errors},
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(request: Request, exc: StarletteHTTPException):  # noqa: ARG001
        code = {404: "not_found", 405: "method_not_allowed"}.get(
            exc.status_code, "http_error"
        )
        message = exc.detail if isinstance(exc.detail, str) else "Request failed."
        return _error_response(exc.status_code, code, message)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception):  # noqa: ARG001
        logger.exception("Unhandled API error: %s", exc)
        return _error_response(
            500,
            "internal_error",
            "An unexpected backend error occurred. Check the backend console for details.",
        )

    @app.get("/", tags=["Meta"], summary="API information")
    async def root() -> dict[str, Any]:
        return {
            "name": settings.app_name,
            "version": settings.version,
            "docs": "/docs",
            "health": "/health",
            "voices": "/voices",
            "generate": "POST /api/tts/generate",
            "local_model": settings.local_model_id,
        }

    @app.get("/health", tags=["Meta"], summary="Backend, engine, and model health")
    async def health(request: Request) -> dict[str, Any]:
        local_status = registry.local.status() if registry.local else None
        online_status = registry.edge.status() if registry.edge else None
        ffmpeg_ok = ffmpeg_available(settings)
        any_engine = bool(
            (local_status and local_status.get("available"))
            or (online_status and online_status.get("available"))
        )
        started_at = getattr(request.app.state, "started_at", time.time())
        return {
            "status": "ok" if ffmpeg_ok and any_engine else "degraded",
            "version": settings.version,
            "environment": settings.environment,
            "uptime_seconds": round(time.time() - started_at, 1),
            "offline_ready": bool(local_status and local_status.get("available") and ffmpeg_ok),
            "ffmpeg": {
                "available": ffmpeg_ok,
                "path": resolve_ffmpeg(settings) if ffmpeg_ok else None,
            },
            "engines": {
                "local": local_status,
                "online": online_status,
            },
            "model": local_status,
            "limits": {
                "max_text_length": settings.max_text_length,
                "rate_limit_per_minute": settings.rate_limit_per_minute,
                "max_concurrent_generations": settings.max_concurrent_generations,
            },
        }

    @app.get("/voices", tags=["Speech"], summary="Engines, voices, and presets")
    async def voices() -> dict[str, Any]:
        return {
            "engines": registry.descriptors(),
            "presets": PRESET_RECIPES,
            "default_engine": "local" if registry.local else "online",
            "notes": [
                "Local generation is offline after the model download.",
                "Online generation requires internet and sends text to Microsoft's Edge TTS service.",
                "Pitch, meme, and funny presets are audio effects; they do not clone or create a new speaker.",
                "Meme Voice supports Khmer Unicode and English text.",
            ],
            "attribution": {
                "local_model": settings.local_model_id,
                "local_model_license": "CC-BY-SA-4.0",
                "local_model_source": "https://huggingface.co/sengtha/khmer-tts-female-v2",
                "training_corpus": "DDD-Cambodia (CC-BY-SA-4.0)",
            },
        }

    @app.get(
        "/api/models/status",
        tags=["Models"],
        summary="Local model download and load status",
    )
    async def model_status() -> dict[str, Any]:
        return {
            "local": registry.local.status() if registry.local else None,
            "online": registry.edge.status() if registry.edge else None,
            "download": {
                "powershell": ".\\scripts\\download-model.ps1",
                "python": "python scripts/download_model.py",
                "model_id": settings.local_model_id,
                "revision": settings.local_model_revision,
                "license": "CC-BY-SA-4.0",
                "requires_restart": False,
            },
            "load_policy": "The model is loaded lazily on the first local generation and reused.",
        }

    @app.post(
        "/api/tts/generate",
        response_model=GenerateResponse,
        tags=["Speech"],
        summary="Generate Khmer speech",
        dependencies=[Depends(require_api_key)],
        responses={
            422: {"model": ErrorResponse},
            429: {"model": ErrorResponse},
            502: {"model": ErrorResponse},
            503: {"model": ErrorResponse},
        },
    )
    async def generate(request_body: GenerateRequest, request: Request):
        return await request.app.state.service.generate(request_body)

    @app.get(
        "/api/tts/audio/{audio_id}",
        tags=["Speech"],
        summary="Retrieve generated audio",
        response_class=FileResponse,
    )
    async def get_audio(
        audio_id: str,
        request: Request,
        download: bool = Query(default=False),
    ):
        found = request.app.state.storage.get(audio_id)
        if found is None:
            raise AppError(
                "Audio file not found. It may have expired; generate it again.",
                code="audio_not_found",
                status_code=404,
            )
        path, record = found
        filename = f"khmer-tts-{audio_id[:8]}.{record.get('format', 'wav')}"
        return FileResponse(
            path,
            media_type=record.get("mime_type", "audio/wav"),
            filename=filename,
            content_disposition_type="attachment" if download else "inline",
            headers={"Cache-Control": "private, max-age=3600"},
        )

    @app.get(
        "/api/tts/history",
        response_model=HistoryResponse,
        tags=["Speech"],
        summary="Recent generated audio",
        dependencies=[Depends(require_api_key)],
    )
    async def history(
        request: Request,
        limit: int = Query(default=20, ge=1, le=100),
    ) -> HistoryResponse:
        items = await asyncio.to_thread(request.app.state.service.history, limit)
        return HistoryResponse(items=items, count=len(items))

    @app.delete(
        "/api/tts/audio/{audio_id}",
        tags=["Speech"],
        summary="Delete a generated audio file",
        dependencies=[Depends(require_api_key)],
    )
    async def delete_audio(audio_id: str, request: Request) -> dict[str, str]:
        deleted = await asyncio.to_thread(request.app.state.storage.delete, audio_id)
        if not deleted:
            raise AppError(
                "Audio file not found.", code="audio_not_found", status_code=404
            )
        return {"deleted": audio_id}

    return app


app = create_app()
