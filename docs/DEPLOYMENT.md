# Deployment Guide

This project is designed for **free, local-first** use. You can also deploy the frontend/backend to free hosting services if you want online access, but local use requires no paid APIs.

## Local deployment (recommended, free)

### Prerequisites
- Windows 11 (tested) / Linux / macOS
- Python 3.10+ (tested with 3.12)
- Node.js 20+ (tested with 24)
- [FFmpeg](https://ffmpeg.org/) (required for effects, pitch/speed/volume, MP3 export)
- ~200-300 MB disk space for dependencies + ~110 MB for the model

### Quick start (Windows)
```powershell
# 1) Check prerequisites
powershell -ExecutionPolicy Bypass -File .\scripts\check-prerequisites.ps1

# 2) Setup everything (venv, deps, model)
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1

# 3) Run both services
powershell -ExecutionPolicy Bypass -File .\scripts\start-all.ps1
```

- Frontend: http://localhost:3000
- Backend API: http://127.0.0.1:8000
- Swagger docs: http://127.0.0.1:8000/docs

### Manual start
```powershell
# Backend
.\scripts\start-backend.ps1

# Frontend (separate terminal)
.\scripts\start-frontend.ps1
```

### Offline use
After downloading the model and installing FFmpeg, local generation works without internet. The online Edge TTS engine is optional and requires internet.

## Free online deployment options

These are options if you want to host it online. Be aware of model size and bandwidth.

### Frontend (free)
- [Vercel](https://vercel.com/) - Free tier, great for Next.js. Set `NEXT_PUBLIC_API_BASE_URL` to your backend URL.
- [Netlify](https://www.netlify.com/) - Free tier.
- [Cloudflare Pages](https://pages.cloudflare.com/) - Free tier.

### Backend (free)
- [Render](https://render.com/) - Free web service (sleeps on inactivity). Model download on first deploy may be slow; consider pre-baking or using a larger disk.
- [Railway](https://railway.app/) - Free credits vary.
- [Render/Render Disk] or [Fly.io](https://fly.io/) - Free allowances exist; check current terms.
- [PythonAnywhere](https://www.pythonanywhere.com/) - Free tier has limitations.

### Considerations for online deployment
- **Model hosting**: The local ONNX model is ~110 MB. Some free hosts have limited disk/network; you may need to download on deploy or use object storage.
- **FFmpeg**: Must be installed in the backend environment.
- **CORS**: Set `CORS_ORIGINS` to your frontend domain.
- **Security**: Consider setting `APP_API_KEY` if exposed publicly.
- **Rate limiting**: The built-in limiter is per-process; use a reverse proxy/rate limiter for multi-instance.
- **Edge TTS**: The online engine is unofficial and may be rate-limited/blocked.
- **No paid APIs required**: The default setup uses only free/local resources.

## Environment variables
See `.env.example` for all options.

## Production notes
- Set `APP_ENV=production`
- Bind to appropriate host/port
- Use a process manager (systemd, PM2, or Windows Service)
- Set up log rotation
- Consider cleanup: outputs are auto-cleaned based on `OUTPUT_RETENTION_HOURS`
