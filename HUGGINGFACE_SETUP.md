# Hugging Face Whisper & PyAnnote Setup Guide

## Overview

The system now uses **Hugging Face Whisper** (free, offline) for speech-to-text transcription and **pyannote** for Voice Activity Detection (VAD). This replaces Google Cloud Speech-to-Text and provides a completely free, offline solution.

## What's Included

### 1. Hugging Face Whisper (Transcription)
- **Free and offline** - No API costs ever
- Works with all Python versions (including 3.14+)
- Uses `transformers` library
- Supports multiple model sizes: `base`, `small`, `medium`, `large`

### 2. PyAnnote (Voice Activity Detection)
- **Free and offline** - Detects when someone is speaking
- Uses `pyannote/speaker-diarization-3.1` and `pyannote/segmentation-3.0`
- Filters out silence/noise before transcription
- Improves accuracy and reduces processing

## Prerequisites

1. **Hugging Face Account** (free)
   - Create account at: https://huggingface.co/join
   - Already have token: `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`

2. **Accept Model Licenses**
   - Visit: https://huggingface.co/pyannote/segmentation-3.0
   - Click "Accept" to accept user conditions
   - Visit: https://huggingface.co/pyannote/speaker-diarization-3.1
   - Click "Accept" to accept user conditions

## Installation

### Step 1: Install Dependencies

```bash
cd backend
venv\Scripts\activate  # Windows
# or
source venv/bin/activate  # Linux/Mac

pip install transformers>=4.35.0
pip install torch>=2.0.0 torchaudio>=2.0.0
pip install pyannote.audio>=3.1.0
```

Or install all at once:
```bash
pip install -r requirements.txt
```

### Step 2: Configure Environment

The token is already configured in `config.py`, but you can also set it in `.env`:

```env
# Hugging Face Configuration
HUGGINGFACE_TOKEN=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

# STT Engine Selection
STT_ENGINE=huggingface  # Options: 'huggingface' or 'whisper'

# Whisper Model Size (Hugging Face)
WHISPER_MODEL=openai/whisper-base  # Options: base, small, medium, large

# Voice Activity Detection
ENABLE_VAD=true  # Set to false to disable VAD
```

### Step 3: Verify Installation

Test the setup:
```bash
python backend/stt_engine.py
```

This will:
1. Load Hugging Face Whisper model (first time downloads ~500MB for base model)
2. Initialize pyannote VAD
3. List available audio devices
4. Record and transcribe 5 seconds of audio

## Model Sizes

Choose based on your needs:

| Model | Size | Speed | Accuracy | RAM Required |
|-------|------|-------|----------|--------------|
| `base` | ~150MB | Fast | Good | ~1GB |
| `small` | ~500MB | Medium | Better | ~2GB |
| `medium` | ~1.5GB | Slower | Great | ~5GB |
| `large` | ~3GB | Slowest | Best | ~10GB |

**Recommendation**: Start with `base` for real-time transcription.

## How It Works

1. **Audio Capture**: Records audio from your microphone in 3-second chunks
2. **Voice Activity Detection**: pyannote checks if the chunk contains speech
3. **Transcription**: Hugging Face Whisper converts speech to text
4. **Lyric Matching**: System matches transcribed text with song lyrics

## Troubleshooting

### Issue: "Model not found" or "Unauthorized"
**Solution**: 
1. Accept model licenses at Hugging Face (links above)
2. Verify your token is correct: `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`

### Issue: "CUDA out of memory"
**Solution**: 
1. Use smaller model: `WHISPER_MODEL=openai/whisper-base`
2. Process shorter audio chunks
3. Disable GPU: Model will automatically use CPU

### Issue: Slow transcription
**Solution**:
1. Use smaller model (base instead of large)
2. Reduce chunk duration: `CHUNK_DURATION_SECONDS=2`
3. Enable GPU if available (automatic)

### Issue: VAD not working
**Solution**:
1. Disable VAD temporarily: `ENABLE_VAD=false`
2. Check pyannote installation: `pip install pyannote.audio --upgrade`

## Performance Tips

1. **For Production**: Use `whisper-base` or `whisper-small` for best speed/accuracy balance
2. **For Accuracy**: Use `whisper-medium` or `whisper-large` if you have powerful hardware
3. **For Speed**: Disable VAD (`ENABLE_VAD=false`) if processing is too slow
4. **For GPU**: Install CUDA-enabled PyTorch for 5-10x speedup

## Benefits Over Google Cloud Speech

✅ **Free forever** - No API costs
✅ **Completely offline** - No internet required
✅ **Privacy** - All processing happens locally
✅ **No limits** - Process as much audio as you want
✅ **Works with Python 3.14+** - No version restrictions

## Next Steps

1. ✅ Accept Hugging Face model licenses
2. ✅ Install dependencies
3. ✅ Configure `.env` file
4. ✅ Test with `python backend/stt_engine.py`
5. ✅ Start the backend: `python backend/app.py`
6. ✅ Start the frontend and test transcription!

## Support

If you encounter issues:
1. Check that all model licenses are accepted
2. Verify your Hugging Face token is valid
3. Ensure all dependencies are installed
4. Try disabling VAD as a test: `ENABLE_VAD=false`

