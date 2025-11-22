# Detailed Setup Guide - Worship Lyrics AI

This guide provides step-by-step instructions for setting up the Worship Lyrics AI system from scratch.

## Prerequisites Installation

### Step 1: Install Python 3.10 or Newer

1. Download Python from https://www.python.org/downloads/
2. During installation, **check "Add Python to PATH"**
3. Verify installation:
   ```bash
   python --version
   ```
   Should show Python 3.10 or higher

### Step 2: Install Node.js and npm

1. Download Node.js LTS version from https://nodejs.org/
2. Run the installer (includes npm automatically)
3. Verify installation:
   ```bash
   node --version
   npm --version
   ```
   Should show versions for both

### Step 3: Install Git (Optional but Recommended)

1. Download Git from https://git-scm.com/downloads
2. Run the installer with default settings
3. Verify installation:
   ```bash
   git --version
   ```

### Step 4: Install Code Editor

- **Visual Studio Code** (Recommended): https://code.visualstudio.com/
- **PyCharm Community Edition**: https://www.jetbrains.com/pycharm/download/

## Backend Setup

### Step 1: Create Virtual Environment

Navigate to the project directory:

```bash
cd worship-lyrics-ai
cd backend
```

Create virtual environment:

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` in your terminal prompt.

### Step 2: Install Python Dependencies

With virtual environment activated:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

This installs:
- Flask and Flask-CORS (web server)
- OpenAI Whisper (speech-to-text)
- PyTorch (required by Whisper)
- sounddevice (audio capture)
- RapidFuzz (fuzzy matching)
- requests, python-dotenv, etc.

**Note:** Whisper will download its model on first use (may take several minutes).

### Step 3: Configure Environment Variables

1. Navigate to project root:
   ```bash
   cd ..
   ```

2. Create `.env` file (copy from `.env.example` if it exists):
   ```bash
   copy .env.example .env
   # On macOS/Linux: cp .env.example .env
   ```

3. Edit `.env` file with your settings:
   ```
   STT_ENGINE=whisper
   WHISPER_MODEL=base
   CONFIDENCE_THRESHOLD=75
   
   GENIUS_API_KEY=your_api_key_here
   ENABLE_ONLINE_FALLBACK=true
   
   AUDIO_DEVICE_INDEX=0
   SAMPLE_RATE=16000
   CHUNK_DURATION_SECONDS=3
   
   FLASK_HOST=127.0.0.1
   FLASK_PORT=5000
   FLASK_DEBUG=false
   
   SONGS_LIBRARY_PATH=songs_library
   METADATA_PATH=config/songs_metadata.json
   ```

### Step 4: Test Audio Devices

Test which audio device to use:

```bash
cd backend
python -c "import sounddevice as sd; print(sd.query_devices())"
```

Note the device index for your microphone. Update `AUDIO_DEVICE_INDEX` in `.env` if needed.

### Step 5: Generate Song Metadata

Parse your song library:

```bash
python song_parser.py
```

This creates/updates `config/songs_metadata.json` with all songs in `songs_library/`.

### Step 6: Test Backend Server

Start the Flask server:

```bash
python app.py
```

You should see:
```
Starting Flask server on 127.0.0.1:5000
Debug mode: False
```

Test health endpoint:
- Open browser: http://localhost:5000/api/health
- Should return JSON with status

## Frontend Setup

### Step 1: Install Dependencies

Navigate to frontend directory:

```bash
cd frontend
```

Install npm packages:

```bash
npm install
```

This installs:
- React and React DOM
- React Router DOM
- Axios
- React Scripts

### Step 2: Configure API URL (Optional)

If backend is on different host/port, create `.env` in frontend directory:

```
REACT_APP_API_URL=http://localhost:5000/api
```

Default is `http://localhost:5000/api` (configured in `frontend/src/services/api.js`).

### Step 3: Test Frontend

Start development server:

```bash
npm start
```

Browser should automatically open to http://localhost:3000

You should see the Control Panel interface.

## Online Fallback Setup (Optional)

### Genius API Key Setup

1. Visit https://genius.com/api-clients
2. Create a Genius account (free)
3. Create a new API client
4. Copy the API access token
5. Add to `.env` file:
   ```
   GENIUS_API_KEY=your_api_token_here
   ENABLE_ONLINE_FALLBACK=true
   ```

**Note:** Online fallback works without API key, but won't fetch from Genius. You can still use manual selection.

## Adding Songs to Library

### Format

Create `.txt` files in `songs_library/` directory:

```
TITLE: Song Name
ARTIST: Artist Name
LANGUAGE: English
DURATION: 3:45

[Verse 1]
Line 1 lyrics here
Line 2 lyrics here

[Chorus]
Chorus line 1
Chorus line 2

[Verse 2]
Next verse lyrics
...
```

### File Naming

Use consistent naming: `song_001.txt`, `song_002.txt`, etc.

### Update Metadata

After adding songs, regenerate metadata:

```bash
cd backend
python song_parser.py
```

Or use the "Reload Metadata" button in the Control Panel.

## Running the Complete System

### Terminal 1 - Backend

```bash
cd worship-lyrics-ai/backend
source venv/bin/activate  # Windows: venv\Scripts\activate
python app.py
```

### Terminal 2 - Frontend

```bash
cd worship-lyrics-ai/frontend
npm start
```

### Usage Flow

1. **Open Control Panel**: http://localhost:3000/control
2. **Open Presentation Mode**: http://localhost:3000/presentation (in new window)
3. **Click "Start Listening"** in Control Panel
4. **Sing or play a song** - system detects and displays automatically
5. **Stop when done**

## Troubleshooting Setup

### Python Issues

**Problem:** `python` command not found
- **Solution:** Use `python3` instead, or add Python to PATH
- **Windows:** Reinstall Python and check "Add to PATH"

**Problem:** `pip` command not found
- **Solution:** Use `python -m pip` instead
- **Windows:** Use `py -m pip`

### Node.js Issues

**Problem:** `npm` command not found
- **Solution:** Reinstall Node.js, ensure npm is included
- Verify: `npm --version` should work

**Problem:** npm install fails
- **Solution:** 
  - Clear npm cache: `npm cache clean --force`
  - Delete `node_modules` and `package-lock.json`
  - Run `npm install` again

### Audio Issues

**Problem:** No audio devices found
- **Solution:**
  - Check microphone is connected
  - Test device in Windows Sound Settings
  - Update `AUDIO_DEVICE_INDEX` in `.env`
  - List devices: `python -c "import sounddevice as sd; print(sd.query_devices())"`

**Problem:** Permission denied for audio
- **Solution:**
  - Check Windows microphone permissions
  - Grant app microphone access in Privacy settings

### Whisper Issues

**Problem:** Whisper model download fails
- **Solution:**
  - Check internet connection (needed for first-time download)
  - Model downloads automatically on first use
  - Larger models (medium, large) take longer
  - Try smaller model: Set `WHISPER_MODEL=base` in `.env`

**Problem:** Out of memory errors
- **Solution:**
  - Use smaller Whisper model (`base` or `small` instead of `large`)
  - Close other applications
  - Reduce `CHUNK_DURATION_SECONDS` in `.env`

### Flask Issues

**Problem:** Port 5000 already in use
- **Solution:**
  - Change `FLASK_PORT=5001` in `.env`
  - Update frontend API URL accordingly

**Problem:** CORS errors
- **Solution:**
  - Flask-CORS should be installed: `pip install flask-cors`
  - Verify `CORS(app)` in `backend/app.py`

### React Issues

**Problem:** Frontend doesn't connect to backend
- **Solution:**
  - Verify backend is running
  - Check backend URL in `frontend/src/services/api.js`
  - Check browser console for errors
  - Verify CORS is enabled

**Problem:** Build fails
- **Solution:**
  - Delete `node_modules` and reinstall
  - Check Node.js version (16+ required)
  - Clear npm cache

## Production Deployment

### Backend

1. Set `FLASK_DEBUG=false` in `.env`
2. Use production WSGI server:
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:5000 app:app
   ```

### Frontend

1. Build production bundle:
   ```bash
   cd frontend
   npm run build
   ```

2. Serve `build/` directory with web server (nginx, Apache, etc.)

3. Or use Electron to package as Windows app (see guide.mdx)

## Next Steps

- Read `guide.mdx` for complete system architecture
- Add your song library to `songs_library/`
- Test with sample songs
- Configure online fallback (optional)
- Customize presentation display styling

## Getting Help

- Check `guide.mdx` for detailed system documentation
- Review error messages in browser console and terminal
- Verify all prerequisites are installed correctly
- Check `.env` configuration matches your setup

