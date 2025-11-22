# Installation Notes

## Current Status

You have Python 3.14.0 and Node.js v20.19.0 installed, which is good!

## Backend Installation Issues

### Issue: Python 3.14 Compatibility
Some packages (notably `numba` which is required by `whisper`) don't yet support Python 3.14. The recommended Python version for this project is **Python 3.10-3.13**.

### Solutions:

**Option 1: Use Python 3.13 or earlier (Recommended)**
1. Install Python 3.13 from https://www.python.org/downloads/
2. During installation, check "Add Python to PATH"
3. Create a new virtual environment:
   ```bash
   cd backend
   python3.13 -m venv venv  # or python3.12, python3.11, python3.10
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

**Option 2: Install packages without Whisper first**
The system can work without online fallback. Let's install everything except Whisper for now:

```bash
cd backend
venv\Scripts\activate
pip install Flask Flask-CORS sounddevice numpy rapidfuzz requests python-dotenv Werkzeug pydub
```

Then install Whisper later when you have Python 3.13 or earlier.

**Option 3: Skip Whisper for now**
The app will work but won't be able to transcribe audio. You can still:
- Manually select songs
- Test the frontend UI
- Generate metadata from song library
- Test the matching system with text input

## Current Installation Steps

### 1. Install Basic Dependencies (Without Whisper)

```bash
cd backend
venv\Scripts\activate
pip install Flask Flask-CORS sounddevice numpy rapidfuzz requests python-dotenv Werkzeug pydub
```

### 2. Create .env File

Create `.env` in the project root:

```env
# STT Configuration
STT_ENGINE=whisper
WHISPER_MODEL=base
CONFIDENCE_THRESHOLD=75

# Online Fallback (Disabled - skip Genius API for now)
GENIUS_API_KEY=
ENABLE_ONLINE_FALLBACK=false

# Audio Configuration
AUDIO_DEVICE_INDEX=0
SAMPLE_RATE=16000
CHUNK_DURATION_SECONDS=3

# Flask Server
FLASK_HOST=127.0.0.1
FLASK_PORT=5000
FLASK_DEBUG=false

# Paths
SONGS_LIBRARY_PATH=songs_library
METADATA_PATH=config/songs_metadata.json
```

### 3. Install Frontend Dependencies

```bash
cd frontend
npm install
```

This should work without issues.

### 4. Generate Metadata

```bash
cd backend
venv\Scripts\activate
python song_parser.py
```

This will parse your song files and create metadata.

### 5. Test Frontend (Without Backend STT)

```bash
cd frontend
npm start
```

Open http://localhost:3000/control

The frontend will work but won't be able to do audio transcription until Whisper is installed.

## Installing Whisper Later

Once you have Python 3.13 or earlier:

```bash
cd backend
# Use Python 3.13
python3.13 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Or install Whisper manually:
```bash
pip install openai-whisper
pip install torch torchaudio
```

## Notes

- **Genius API**: We've disabled online fallback by default. The system works completely offline.
- **Whisper**: Required for speech-to-text. Can be installed later with compatible Python version.
- **Frontend**: Should install without issues.
- **Metadata**: Can be generated immediately from your song files.

## Quick Start (Without Audio)

Even without Whisper installed, you can:
1. Test the UI
2. Manually select songs
3. See presentation mode
4. Test the matching algorithm with manual text input

