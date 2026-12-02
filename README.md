# Khmer TTS Studio

A complete, **free-to-start** Khmer text-to-speech platform with local offline generation and an optional online Edge TTS engine. Built with Next.js/TypeScript/Tailwind frontend and Python/FastAPI backend.

## Features

- **Local offline TTS** - Uses the [sengtha/khmer-tts-female-v2](https://huggingface.co/sengtha/khmer-tts-female-v2) ONNX VITS model (CC-BY-SA-4.0). Works without internet after download.
- **Optional online TTS** - Edge TTS with verified Khmer voices (`km-KH-PisethNeural` male, `km-KH-SreymomNeural` female). Clearly labeled as unofficial/online.
- **Khmer Unicode support** - Full support for Khmer script with proper rendering.
- **Voice effects** - Speed, pitch, volume controls plus funny presets (High-pitched, Deep, Robot, Fast, Slow). Effects are applied with FFmpeg.
- **Audio export** - Download as WAV or MP3.
- **History** - Recent generations stored locally with quick replay and deletion.
- **Dark professional UI** - Responsive design with Khmer fonts.
- **Health monitoring** - Real-time status of backend, model, and FFmpeg.
- **No paid APIs** - Everything runs locally or uses free services.

## Quick Start (Windows)

### Prerequisites
- Windows 11
- Python 3.10+ 
- Node.js 20+
- [FFmpeg](https://ffmpeg.org/) (install via `winget install Gyan.FFmpeg`)

### Installation & Running

```powershell
# 1. Check prerequisites
powershell -ExecutionPolicy Bypass -File .\scripts\check-prerequisites.ps1

# 2. One-time setup (creates venv, installs deps, downloads model)
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1

# 3. Start both backend and frontend
powershell -ExecutionPolicy Bypass -File .\scripts\start-all.ps1
```

After starting:
- **Web UI:** http://localhost:3000
- **API:** http://127.0.0.1:8000
- **Swagger Docs:** http://127.0.0.1:8000/docs

### Manual Start (separate terminals)

```powershell
# Terminal 1 - Backend
powershell -ExecutionPolicy Bypass -File .\scripts\start-backend.ps1

# Terminal 2 - Frontend  
powershell -ExecutionPolicy Bypass -File .\scripts\start-frontend.ps1
```

## Project Structure

```
Khmer TTS Studio/
├── backend/           # FastAPI backend
│   ├── app/           # Application code
│   │   ├── engines/   # TTS engine implementations
│   │   ├── services/  # Business logic
│   │   └── ...
│   └── tests/         # Backend tests
├── frontend/          # Next.js frontend
│   ├── app/           # App router pages
│   ├── components/    # React components
│   └── lib/           # Utilities and API client
├── scripts/           # PowerShell and Python scripts
├── models/            # Local TTS models
├── outputs/           # Generated audio files
└── docs/              # Documentation
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Backend, engine, and model health status |
| `/voices` | GET | Available engines, voices, and presets |
| `/api/models/status` | GET | Local model download/load status |
| `/api/tts/generate` | POST | Generate speech from text |
| `/api/tts/audio/{id}` | GET | Retrieve generated audio |
| `/api/tts/history` | GET | Get recent generations |
| `/api/tts/audio/{id}` | DELETE | Delete a generation |

See [Swagger docs](http://127.0.0.1:8000/docs) for detailed API documentation.

## Model Information

**Local Model:** [sengtha/khmer-tts-female-v2](https://huggingface.co/sengtha/khmer-tts-female-v2)
- License: CC-BY-SA-4.0
- Trained on: DDD-Cambodia
- Format: ONNX VITS
- Sample Rate: 22050 Hz
- Size: ~110 MB
- Voice: Female (single voice)

**Online Voices (Edge TTS):**
- `km-KH-PisethNeural` - Male
- `km-KH-SreymomNeural` - Female

## Testing

```powershell
# Run all backend tests
powershell -ExecutionPolicy Bypass -File .\scripts\test.ps1

# Or manually
cd backend
..\ .venv\Scripts\python.exe -m pytest -q
```

All 38 backend tests pass, covering API endpoints, audio processing, text validation, and real model integration.

## Limitations

- **Single local voice**: The current local model only supports one female voice
- **Effect-based pitch**: Pitch changes are audio effects, not true voice cloning
- **Online engine**: Edge TTS is unofficial, requires internet, and may be rate-limited
- **CPU inference**: Local model runs on CPU by default (GPU can be used if onnxruntime-gpu is installed)
- **Text length**: Limited to 1000 characters per generation
- **Rate limiting**: 60 requests per minute per client (configurable)

## Free Use

This project is designed to be completely free to use:
- No API keys required
- No paid subscriptions
- No cloud GPU costs
- Local model runs on your own hardware
- All dependencies are open source

## Documentation

- [Deployment Guide](docs/DEPLOYMENT.md) - Local and free online deployment options
- [Training Guide](docs/TRAINING.md) - Architecture for fine-tuning and adding models
- [Models README](models/README.md) - Model information and attribution

## License

- **Application code**: MIT License
- **Local model** (sengtha/khmer-tts-female-v2): CC-BY-SA-4.0
- **Training corpus** (DDD-Cambodia): CC-BY-SA-4.0
- **Edge TTS**: Uses Microsoft's service (third-party, unofficial)

## Acknowledgments

- [sengtha](https://huggingface.co/sengtha) for the Khmer TTS model
- [DDD-Cambodia](https://www.dddcambodia.org/) for the training corpus
- [Coqui/VITS](https://github.com/jaywalnut310/vits) for the TTS architecture
- [Microsoft Edge TTS](https://github.com/rany2/edge-tts) for the online engine option
