"""Filesystem storage for generated audio and small JSON history records."""

from __future__ import annotations

import json
import os
import re
import shutil
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import Settings

ID_RE = re.compile(r"^[a-f0-9]{32}$")
MIME_BY_FORMAT = {"wav": "audio/wav", "mp3": "audio/mpeg"}


class AudioStorage:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.output_dir = settings.output_dir
        self.audio_dir = self.output_dir / "audio"
        self.history_dir = self.output_dir / "history"
        self.tmp_dir = self.output_dir / "tmp"
        for path in (self.output_dir, self.audio_dir, self.history_dir, self.tmp_dir):
            path.mkdir(parents=True, exist_ok=True)

    def new_id(self) -> str:
        return uuid.uuid4().hex

    def create_temp_dir(self, request_id: str) -> Path:
        path = self.tmp_dir / request_id
        path.mkdir(parents=True, exist_ok=False)
        return path

    def persist(self, temporary_audio: Path, record: dict[str, Any]) -> dict[str, Any]:
        audio_id = str(record["id"])
        if not ID_RE.fullmatch(audio_id):
            raise ValueError("Invalid audio id")
        audio_format = str(record.get("format", "wav")).lower()
        if audio_format not in MIME_BY_FORMAT:
            raise ValueError("Invalid audio format")

        final_audio = self.audio_dir / f"{audio_id}.{audio_format}"
        if final_audio.parent.resolve() != self.audio_dir.resolve():
            raise ValueError("Invalid destination path")
        os.replace(temporary_audio, final_audio)
        record = dict(record)
        record["filename"] = final_audio.name
        record["mime_type"] = MIME_BY_FORMAT[audio_format]

        history_path = self.history_dir / f"{audio_id}.json"
        temp_history = self.history_dir / f".{audio_id}.tmp"
        try:
            temp_history.write_text(
                json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            os.replace(temp_history, history_path)
        except Exception:
            final_audio.unlink(missing_ok=True)
            temp_history.unlink(missing_ok=True)
            raise
        return record

    def get(self, audio_id: str) -> tuple[Path, dict[str, Any]] | None:
        if not ID_RE.fullmatch(audio_id):
            return None
        history_path = self.history_dir / f"{audio_id}.json"
        if not history_path.is_file():
            return None
        try:
            record = json.loads(history_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(record, dict):
            return None
        audio_format = str(record.get("format", "wav")).lower()
        if audio_format not in MIME_BY_FORMAT:
            return None
        audio_path = self.audio_dir / f"{audio_id}.{audio_format}"
        if not audio_path.is_file():
            return None
        return audio_path, record

    def list_recent(self, limit: int = 20) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        for history_path in self.history_dir.glob("*.json"):
            if not ID_RE.fullmatch(history_path.stem):
                continue
            try:
                record = json.loads(history_path.read_text(encoding="utf-8"))
                if isinstance(record, dict) and record.get("id"):
                    records.append(record)
            except (OSError, ValueError):
                continue
        records.sort(key=lambda item: item.get("created_at", ""), reverse=True)
        return records[: max(1, min(limit, 100))]

    def delete(self, audio_id: str) -> bool:
        found = self.get(audio_id)
        if found is None:
            return False
        audio_path, _ = found
        audio_path.unlink(missing_ok=True)
        (self.history_dir / f"{audio_id}.json").unlink(missing_ok=True)
        return True

    def cleanup(self) -> dict[str, int]:
        """Remove expired files and enforce a maximum output count."""
        removed_audio = 0
        removed_history = 0
        now = time.time()
        retention_seconds = max(0, self.settings.output_retention_hours) * 3600
        records = []
        for history_path in self.history_dir.glob("*.json"):
            if not ID_RE.fullmatch(history_path.stem):
                continue
            try:
                record = json.loads(history_path.read_text(encoding="utf-8"))
                if isinstance(record, dict):
                    record["_history_path"] = str(history_path)
                    records.append(record)
            except (OSError, ValueError):
                history_path.unlink(missing_ok=True)

        records.sort(key=lambda item: item.get("created_at", ""), reverse=True)
        keep_limit = max(1, self.settings.max_output_files)
        for index, record in enumerate(records):
            expired = False
            if retention_seconds > 0:
                created = record.get("created_at")
                if isinstance(created, str):
                    try:
                        created_dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
                        if created_dt.tzinfo is None:
                            created_dt = created_dt.replace(tzinfo=timezone.utc)
                        expired = (datetime.now(timezone.utc) - created_dt).total_seconds() > retention_seconds
                    except ValueError:
                        expired = False
            if expired or index >= keep_limit:
                audio_format = str(record.get("format", "wav")).lower()
                if audio_format in MIME_BY_FORMAT:
                    audio_path = self.audio_dir / f"{record.get('id')}.{audio_format}"
                    if audio_path.is_file():
                        audio_path.unlink(missing_ok=True)
                        removed_audio += 1
                history_path = Path(record.get("_history_path", ""))
                if history_path.is_file():
                    history_path.unlink(missing_ok=True)
                    removed_history += 1

        # Stale temporary request directories (for example after a hard crash).
        for child in self.tmp_dir.iterdir() if self.tmp_dir.exists() else []:
            if not child.is_dir():
                continue
            try:
                if now - child.stat().st_mtime > 2 * 3600:
                    shutil.rmtree(child, ignore_errors=True)
            except OSError:
                continue

        return {"removed_audio": removed_audio, "removed_history": removed_history}
