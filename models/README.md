# Khmer TTS Studio Models

This directory stores local TTS models. The recommended local model is downloaded automatically by the setup scripts.

## Recommended model (local, offline)

- **Model:** `sengtha/khmer-tts-female-v2`  
- **Source:** [https://huggingface.co/sengtha/khmer-tts-female-v2](https://huggingface.co/sengtha/khmer-tts-female-v2)  
- **License:** CC-BY-SA-4.0  
- **Format:** ONNX (VITS)  
- **Sample rate:** 22050 Hz  
- **Size:** ~110 MB  
- **Voices:** Female (single voice)

The model is trained on the DDD-Cambodia corpus.

## Download

Run the download script:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\download-model.ps1
```

Or manually:

```bash
python scripts/download_model.py
```

## Notes

- The model is pinned to a specific revision for reproducibility.
- Files are validated with SHA-256 checksums.
- After download, the backend loads the model lazily on first use and reuses it.
- Local generation works offline once downloaded and FFmpeg is installed.
- No API keys or cloud GPU are required for local inference (CPU works fine).
- The `facebook/mms-tts-khm` model exists but uses CC-BY-NC-4.0 (non-commercial) and was not selected for this project.
