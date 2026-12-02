"""Local, fully offline Khmer VITS engine running through ONNX Runtime."""

from __future__ import annotations

import asyncio
import json
import os
import threading
import time
import wave
from pathlib import Path
from typing import Any

from ..config import Settings
from ..errors import (
    EngineFailureError,
    EngineUnavailableError,
    TextValidationError,
)
from .base import RawAudio, TTSEngine, VoiceOption

MODEL_FILE = "khmer_tts_v3.onnx"
META_FILE = "tts_meta.json"
EXPECTED_MODEL_BYTES = 114_696_756
MAX_TOKENS = 4_000


class LocalOnnxEngine(TTSEngine):
    id = "local"
    label = "Local ONNX"
    mode = "local"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.model_dir = settings.model_dir
        self.model_path = self.model_dir / MODEL_FILE
        self.meta_path = self.model_dir / META_FILE
        self._session: Any = None
        self._id_to_char: list[str] = []
        self._char_to_id: dict[str, int] = {}
        self._blank_id: int | None = None
        self._sample_rate = 22_050
        self._load_lock = threading.Lock()
        self._infer_lock = threading.Lock()
        self._loading = False
        self._loaded_at: float | None = None
        self._load_error: str | None = None
        self._provider: str | None = None
        self._voices = [
            VoiceOption(
                id="km-female-local",
                label="Sreymom (local female)",
                gender="female",
                description=(
                    "Single-speaker Khmer female voice from an offline VITS model. "
                    "Works without internet after the model is downloaded."
                ),
                sample_rate=22_050,
            )
        ]
        self._read_metadata_quietly()

    @property
    def voices(self) -> list[VoiceOption]:
        return list(self._voices)

    def _read_metadata_quietly(self) -> None:
        if not self.meta_path.is_file():
            return
        try:
            meta = json.loads(self.meta_path.read_text(encoding="utf-8"))
            sample_rate = int(meta.get("sample_rate", 22_050))
            vocab = meta.get("vocab") or []
            if sample_rate > 0 and vocab:
                self._sample_rate = sample_rate
                for voice in self._voices:
                    object.__setattr__(voice, "sample_rate", sample_rate)
        except (OSError, ValueError, TypeError):
            return

    def _files_ready(self) -> tuple[bool, str | None]:
        if not self.model_path.is_file():
            return False, (
                "Local model is not downloaded. Run scripts/download-model.ps1 "
                "(or python scripts/download_model.py) to install it."
            )
        if not self.meta_path.is_file():
            return False, "Model metadata (tts_meta.json) is missing. Re-download the model."
        size = self.model_path.stat().st_size
        if size < 1_000_000:
            return False, "Local model file looks incomplete. Re-download the model."
        return True, None

    def status(self) -> dict[str, Any]:
        ready, reason = self._files_ready()
        model_size = self.model_path.stat().st_size if self.model_path.is_file() else 0
        return {
            "id": self.id,
            "enabled": self.settings.local_enabled,
            "available": ready and self.settings.local_enabled,
            "downloaded": ready,
            "loaded": self._session is not None,
            "loading": self._loading,
            "model_id": self.settings.local_model_id,
            "revision": self.settings.local_model_revision,
            "license": "CC-BY-SA-4.0",
            "sample_rate": self._sample_rate,
            "size_bytes": model_size,
            "provider": self._provider,
            "loaded_at": self._loaded_at,
            "load_error": self._load_error,
            "note": reason
            or (
                "Runs locally with ONNX Runtime. The model is loaded once and reused. "
                "No internet connection is required after download."
            ),
            "expected_size_bytes": EXPECTED_MODEL_BYTES,
        }

    def _select_providers(self) -> list[str]:
        import onnxruntime as ort

        available = set(ort.get_available_providers())
        requested = self.settings.onnx_provider
        if requested in {"cuda", "gpu"} and "CUDAExecutionProvider" in available:
            return ["CUDAExecutionProvider", "CPUExecutionProvider"]
        if requested == "auto" and "CUDAExecutionProvider" in available:
            # The default dependency is CPU-only; this branch only activates if
            # the operator installed onnxruntime-gpu.
            return ["CUDAExecutionProvider", "CPUExecutionProvider"]
        return ["CPUExecutionProvider"]

    def load(self) -> None:
        if self._session is not None:
            return
        ready, reason = self._files_ready()
        if not ready:
            raise EngineUnavailableError(
                reason or "Local model is not available.",
                code="model_not_downloaded",
                details={"model_dir": str(self.model_dir)},
            )

        with self._load_lock:
            if self._session is not None:
                return
            self._loading = True
            self._load_error = None
            started = time.perf_counter()
            try:
                import numpy as np  # noqa: F401  (validates dependency early)
                import onnxruntime as ort

                meta = json.loads(self.meta_path.read_text(encoding="utf-8"))
                vocab = meta.get("vocab")
                if not isinstance(vocab, list) or not vocab:
                    raise ValueError("tts_meta.json has no vocabulary")
                self._id_to_char = [str(char) for char in vocab]
                self._char_to_id = {char: index for index, char in enumerate(self._id_to_char)}
                blank = meta.get("blank")
                if not isinstance(blank, str) or blank not in self._char_to_id:
                    raise ValueError("tts_meta.json has an invalid blank token")
                self._blank_id = self._char_to_id[blank]
                self._sample_rate = int(meta.get("sample_rate", 22_050))
                if self._sample_rate < 8_000 or self._sample_rate > 48_000:
                    raise ValueError("tts_meta.json has an unsupported sample rate")

                options = ort.SessionOptions()
                options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
                options.intra_op_num_threads = min(4, os.cpu_count() or 1)
                options.inter_op_num_threads = 1
                providers = self._select_providers()
                session = ort.InferenceSession(
                    str(self.model_path), sess_options=options, providers=providers
                )
                # Validate the expected graph interface before accepting requests.
                inputs = {item.name for item in session.get_inputs()}
                if not {"x", "x_lengths"}.issubset(inputs):
                    raise ValueError(f"Unexpected ONNX inputs: {sorted(inputs)}")

                self._session = session
                self._provider = session.get_providers()[0] if session.get_providers() else "CPUExecutionProvider"
                self._loaded_at = time.time()
                self._load_error = None
                _ = started
            except Exception as exc:  # noqa: BLE001 - converted to an API error
                self._session = None
                self._load_error = f"{type(exc).__name__}: {exc}"
                raise EngineUnavailableError(
                    "The local Khmer model could not be loaded. "
                    "Check the model files and backend logs, or re-run the download script.",
                    code="model_load_failed",
                    details={"error": self._load_error},
                ) from exc
            finally:
                self._loading = False

    async def synthesize(
        self,
        *,
        text: str,
        voice_id: str,
        destination: Path,
        request_id: str,
    ) -> RawAudio:
        if not self.settings.local_enabled:
            raise EngineUnavailableError(
                "The local engine is disabled by configuration.",
                code="local_disabled",
            )
        voice = self.get_voice(voice_id)
        return await asyncio.to_thread(
            self._synthesize_sync,
            text=text,
            voice=voice,
            destination=destination,
            request_id=request_id,
        )

    def _tokenize(self, text: str) -> tuple[list[int], list[str]]:
        assert self._blank_id is not None
        unknown_khmer = sorted(
            {
                char
                for char in text
                if (
                    ("\u1780" <= char <= "\u17ff")
                    or ("\u19e0" <= char <= "\u19ff")
                )
                and char not in self._char_to_id
            }
        )
        if unknown_khmer:
            readable = ", ".join(f"U+{ord(char):04X}" for char in unknown_khmer[:8])
            raise TextValidationError(
                "The local voice does not support these Khmer characters: "
                f"{readable}. Remove or replace them and try again.",
                code="unsupported_characters",
                details={"codepoints": [f"U+{ord(char):04X}" for char in unknown_khmer]},
            )

        space_id = self._char_to_id.get(" ")
        warnings: list[str] = []
        ids: list[int] = []
        skipped: set[str] = set()
        for char in text:
            token = self._char_to_id.get(char)
            if token is not None:
                ids.append(token)
            elif char.isspace() and space_id is not None:
                ids.append(space_id)
            else:
                skipped.add(char)

        if not ids:
            raise TextValidationError(
                "The local voice could not turn this text into tokens. "
                "Use standard Khmer letters, digits, and punctuation.",
                code="untokenizable_text",
            )
        if skipped:
            warnings.append(
                "Some characters were not supported by the local model and were skipped."
            )

        blank = self._blank_id
        tokens: list[int] = [blank]
        for token in ids:
            tokens.extend((token, blank))
        if len(tokens) > MAX_TOKENS:
            raise TextValidationError(
                "The text is too long for the local model in one request. "
                "Shorten it and generate again.",
                code="text_too_long_for_model",
                details={"tokens": len(tokens), "max_tokens": MAX_TOKENS},
            )
        return tokens, warnings

    def _synthesize_sync(
        self,
        *,
        text: str,
        voice: VoiceOption,
        destination: Path,
        request_id: str,
    ) -> RawAudio:
        import numpy as np

        self.load()
        tokens, warnings = self._tokenize(text)
        assert self._session is not None

        with self._infer_lock:
            x = np.asarray([tokens], dtype=np.int64)
            x_lengths = np.asarray([len(tokens)], dtype=np.int64)
            try:
                output = self._session.run(
                    None, {"x": x, "x_lengths": x_lengths}
                )[0]
            except Exception as exc:  # noqa: BLE001
                raise EngineFailureError(
                    "Local speech generation failed. Try shorter text or restart the backend.",
                    code="local_inference_failed",
                    details={"error": f"{type(exc).__name__}: {exc}", "request_id": request_id},
                ) from exc

        waveform = np.asarray(output, dtype=np.float32).reshape(-1)
        if waveform.size == 0:
            raise EngineFailureError(
                "The local model returned empty audio.", code="empty_audio"
            )
        if not np.all(np.isfinite(waveform)):
            raise EngineFailureError(
                "The local model returned invalid audio samples.", code="invalid_audio"
            )
        peak = float(np.max(np.abs(waveform)))
        if peak < 1e-5:
            raise EngineFailureError(
                "The local model returned silence. Check the Khmer text and try again.",
                code="silent_audio",
            )
        waveform = waveform / peak * 0.95

        duration = waveform.size / float(self._sample_rate)
        if duration < 0.15:
            raise EngineFailureError(
                "Generated audio was too short. Add more text and try again.",
                code="audio_too_short",
            )

        pcm = (np.clip(waveform, -1.0, 1.0) * 32767.0).astype(np.int16)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(destination), "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(self._sample_rate)
            handle.writeframes(pcm.tobytes())

        return RawAudio(
            path=destination,
            sample_rate=self._sample_rate,
            format="wav",
            warnings=warnings,
            metadata={
                "provider": self._provider,
                "tokens": len(tokens),
                "voice_label": voice.label,
            },
        )
