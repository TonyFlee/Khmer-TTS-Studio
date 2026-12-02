#!/usr/bin/env python3
"""Download and validate the local Khmer TTS model.

The model is a single-speaker VITS voice exported to ONNX. It runs fully
offline on CPU with ONNX Runtime. Pinned revisions and SHA-256 checksums keep
the download reproducible.

License: CC-BY-SA-4.0 (sengtha/khmer-tts-female-v2, trained on DDD-Cambodia).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

MODEL_ID = "sengtha/khmer-tts-female-v2"
REVISION = "c6fde511a839c4f20cdce96e2a35735d493030d2"
MODEL_FILE = "khmer_tts_v3.onnx"
META_FILE = "tts_meta.json"
FILES = {
    MODEL_FILE: {
        "sha256": "4a7dbd45b74892c83d95bf742d380725c977db481f0163701b519c568d206a12",
        "size": 114_696_756,
    },
    META_FILE: {
        "sha256": "157d8120182f0194804e62e967f6c53270b54f2928d1bfdbb9539220d63db646",
        "size": 1_922,
    },
}
ATTRIBUTION = {
    "model_id": MODEL_ID,
    "revision": REVISION,
    "license": "CC-BY-SA-4.0",
    "source": f"https://huggingface.co/{MODEL_ID}",
    "author": "sengtha (iAny)",
    "architecture": "VITS (Coqui TTS), exported to ONNX",
    "training_corpus": "DDD-Cambodia Khmer speech corpus (CC-BY-SA-4.0)",
    "notes": (
        "ShareAlike: derivatives of the voice must be shared under CC-BY-SA-4.0 "
        "with attribution to the model author and DDD-Cambodia."
    ),
}


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(url: str, destination: Path, expected_size: int) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(destination.suffix + ".part")
    partial.unlink(missing_ok=True)
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Khmer-TTS-Studio/1.0 (+local model downloader)"},
    )
    print(f"Downloading {destination.name} ({expected_size / 1024 / 1024:.1f} MB)...")
    started = time.time()
    try:
        with urllib.request.urlopen(request, timeout=60) as response, partial.open("wb") as out:
            total = int(response.headers.get("Content-Length") or expected_size)
            done = 0
            next_report = 10
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                done += len(chunk)
                percent = int(done * 100 / total) if total else 0
                if percent >= next_report:
                    print(f"  {percent:3d}%  {done / 1024 / 1024:.1f} MB")
                    next_report += 10
        os.replace(partial, destination)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        partial.unlink(missing_ok=True)
        raise RuntimeError(
            f"Download failed for {url}: {exc}. Check your internet connection and retry."
        ) from exc
    elapsed = max(0.001, time.time() - started)
    print(f"  done in {elapsed:.1f}s ({expected_size / 1024 / 1024 / elapsed:.1f} MB/s)")


def verify_file(path: Path, expected_sha: str, expected_size: int) -> None:
    if not path.is_file():
        raise RuntimeError(f"Missing file: {path}")
    size = path.stat().st_size
    if size != expected_size:
        raise RuntimeError(f"{path.name} has size {size}, expected {expected_size}")
    actual = sha256(path)
    if actual.lower() != expected_sha.lower():
        raise RuntimeError(
            f"{path.name} checksum mismatch.\n  expected {expected_sha}\n  actual   {actual}"
        )


def validate_metadata(path: Path) -> None:
    try:
        meta = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"{path.name} is not valid JSON: {exc}") from exc
    vocab = meta.get("vocab")
    if not isinstance(vocab, list) or not vocab:
        raise RuntimeError("tts_meta.json is missing a vocabulary")
    if not any("\u1780" <= str(char) <= "\u17ff" for char in vocab):
        raise RuntimeError("tts_meta.json contains no Khmer characters; wrong model?")
    if meta.get("add_blank") is not True:
        raise RuntimeError("Unexpected model tokenizer: add_blank is not true")
    if meta.get("blank") not in vocab:
        raise RuntimeError("Unexpected model tokenizer: blank token is missing")
    if int(meta.get("sample_rate", 0)) not in {16000, 22050, 24000, 44100}:
        raise RuntimeError("Unexpected sample rate in tts_meta.json")
    print(
        f"  metadata OK: {len(vocab)} tokens, {meta.get('sample_rate')} Hz, "
        f"blank={meta.get('blank')!r}"
    )


def validate_onnx(path: Path) -> None:
    try:
        import onnxruntime as ort
    except ImportError:
        print("  WARNING: onnxruntime is not installed; skipped graph load validation.")
        print("           Install backend requirements, then run this script again.")
        return
    try:
        session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
        inputs = {item.name for item in session.get_inputs()}
        if not {"x", "x_lengths"}.issubset(inputs):
            raise RuntimeError(f"Unexpected ONNX inputs: {sorted(inputs)}")
        outputs = [item.name for item in session.get_outputs()]
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"ONNX Runtime could not load the model: {exc}") from exc
    print(f"  ONNX OK: inputs={sorted(inputs)}, outputs={outputs}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Download the offline Khmer TTS model")
    parser.add_argument(
        "--model-dir",
        type=Path,
        default=project_root() / "models" / "khmer-tts-female-v2",
        help="Destination directory (default: models/khmer-tts-female-v2)",
    )
    parser.add_argument(
        "--force", action="store_true", help="Re-download even if files exist"
    )
    args = parser.parse_args()
    model_dir: Path = args.model_dir.resolve()
    model_dir.mkdir(parents=True, exist_ok=True)

    print(f"Model: {MODEL_ID} @ {REVISION[:12]}")
    print(f"Target: {model_dir}")
    print("License: CC-BY-SA-4.0 (non-commercial restriction does NOT apply; attribution and share-alike do)")

    for filename, info in FILES.items():
        destination = model_dir / filename
        valid_existing = False
        if destination.is_file() and not args.force:
            try:
                if destination.stat().st_size == info["size"] and sha256(destination) == info["sha256"]:
                    print(f"  {filename} already present and verified.")
                    valid_existing = True
                else:
                    print(f"  {filename} exists but failed validation; re-downloading.")
            except OSError:
                valid_existing = False
        if not valid_existing:
            url = f"https://huggingface.co/{MODEL_ID}/resolve/{REVISION}/{filename}"
            download(url, destination, info["size"])
            verify_file(destination, info["sha256"], info["size"])
            print(f"  {filename} verified (SHA-256).")

    validate_metadata(model_dir / META_FILE)
    validate_onnx(model_dir / MODEL_FILE)

    manifest = {
        **ATTRIBUTION,
        "downloaded_at": datetime.now(timezone.utc).isoformat(),
        "files": {
            filename: {
                "sha256": info["sha256"],
                "size": info["size"],
            }
            for filename, info in FILES.items()
        },
    }
    (model_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("\nModel ready for offline use.")
    print(f"  {model_dir / MODEL_FILE}")
    print("Restart the backend if it was running while files were replaced.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
