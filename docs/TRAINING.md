# Training & Fine-tuning Architecture

This document outlines how to extend Khmer TTS Studio with fine-tuned models in the future.

## Current architecture
- **Frontend**: Next.js 15 + TypeScript + Tailwind CSS
- **Backend**: FastAPI + Python
- **Local engine**: ONNX Runtime with a VITS model (`sengtha/khmer-tts-female-v2`)
- **Effects**: FFmpeg post-processing
- **Storage**: Local filesystem (outputs/, history/)

The system is designed to be model-agnostic - new engines/models can be added via the `EngineRegistry`.

## Adding a new model

### 1. Prepare your model
You need a VITS-compatible ONNX model or convert from PyTorch. Common approaches:
- Use [Coqui XTTS](https://github.com/coqui-ai/TTS), [VITS](https://github.com/jaywalnut310/vits), or [Piper](https://github.com/rhasspy/piper)
- Export to ONNX with appropriate opset
- Ensure compatibility with ONNX Runtime

### 2. Create model directory
```
models/
  your-model-name/
    model.onnx
    config.json (or tts_meta.json)
    vocab.json / symbols
    README.md (license info)
```

### 3. Add engine implementation
Create a new engine in `backend/app/engines/` following `local_onnx.py` as a template:
- Implement `TTSEngine` interface from `base.py`
- Handle tokenization, inference, and audio post-processing
- Add to `EngineRegistry`

### 4. Update configuration
Add model settings to `config.py` and update `.env.example`.

### 5. Update UI
Add voice/engine options in the frontend types and components.

## Data requirements for fine-tuning

### Minimum requirements
- **Audio**: 1-10 hours of clean, single-speaker Khmer audio (16-22 kHz recommended)
- **Transcripts**: Accurate Khmer Unicode transcriptions for each audio file
- **Format**: WAV files, consistent recording conditions
- **Quality**: Clear speech, minimal background noise, consistent microphone

### Recommended for better quality
- **Audio**: 10+ hours of diverse content
- **Phonetic coverage**: Include numbers, punctuation, common words
- **Validation set**: Hold out 5-10% for evaluation
- **Normalization**: Consistent volume, no clipping

### Data sources (free/public)
- [Common Voice](https://commonvoice.mozilla.org/) - Mozilla's multilingual dataset (check Khmer availability and license)
- [OpenSLR](https://openslr.org/) - Open speech resources
- [Kaggle](https://www.kaggle.com/) - Various speech datasets
- Custom recordings (must have proper rights/licenses)

## Training workflow (high-level)

1. **Data preparation**: Clean audio, normalize transcripts, align text-audio
2. **Preprocessing**: Resample to model sample rate, extract features
3. **Training**: Use VITS/Piper training scripts (GPU recommended but possible on CPU for small models)
4. **Export**: Convert to ONNX for CPU inference
5. **Validation**: Test with the API, check quality and pronunciation
6. **Integration**: Add to Khmer TTS Studio with proper attribution and license

## Tools & frameworks (free)
- [Piper](https://github.com/rhasspy/piper) - Easy training/inference, ONNX export built-in
- [Coqui TTS](https://github.com/coqui-ai/TTS) - Comprehensive TTS framework
- [VITS](https://github.com/jaywalnut310/vits) - Original VITS implementation
- [Monotonic Alignment Search](https://github.com/DiffSinger/Monotonic-Alignment-Search) - For alignment

## License considerations
- **Your model**: Choose a license that fits your use case (MIT, Apache 2.0, CC-BY, CC-BY-SA, etc.)
- **Training data**: Must respect the license of your training data
- **Attribution**: Update UI and docs with proper credits
- **Commercial use**: Check both model and data licenses (e.g., CC-BY-NC prohibits commercial use)

## Tips
- Start with fine-tuning an existing Khmer model if available
- Use GPU acceleration for training (Google Colab has free GPU tiers)
- Keep models small for CPU inference (the current model is ~110MB, works well on CPU)
- Test on the target hardware (GTX 1650 4GB is sufficient for inference)
- Document your model card with training data, license, and limitations
