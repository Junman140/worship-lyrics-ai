# Google Cloud Speech-to-Text Setup Guide

## Why Use Google Cloud Speech-to-Text?

- ✅ Works with Python 3.14 (no compatibility issues)
- ✅ Very fast and accurate
- ✅ Free tier: 60 minutes of audio per month
- ✅ Better accuracy than Whisper for many use cases
- ✅ Handles accents well

## Setup Steps

### Step 1: Create Google Cloud Project

1. Go to https://console.cloud.google.com/
2. Sign in with your Google account
3. Click "Select a project" → "New Project"
4. Enter project name (e.g., "worship-lyrics-ai")
5. Click "Create"

### Step 2: Enable Speech-to-Text API

1. In Google Cloud Console, go to "APIs & Services" → "Library"
2. Search for "Cloud Speech-to-Text API"
3. Click on it and click "Enable"

### Step 3: Create Service Account

1. Go to "APIs & Services" → "Credentials"
2. Click "Create Credentials" → "Service Account"
3. Enter name: "worship-lyrics-stt"
4. Click "Create and Continue"
5. Skip role assignment (or add "Cloud Speech Client" role)
6. Click "Done"

### Step 4: Create and Download Key

1. Click on the service account you just created
2. Go to "Keys" tab
3. Click "Add Key" → "Create new key"
4. Choose "JSON" format
5. Click "Create"
6. **Save the downloaded JSON file** to your project directory (e.g., `google-credentials.json`)

### Step 5: Configure .env File

Add to your `.env` file:

```env
# STT Configuration
STT_ENGINE=google
GOOGLE_CLOUD_PROJECT_ID=your-project-id
GOOGLE_CLOUD_CREDENTIALS_JSON=google-credentials.json
GOOGLE_CLOUD_LANGUAGE_CODE=en-US
```

**Important:** 
- Replace `your-project-id` with your actual Google Cloud project ID
- Make sure `google-credentials.json` is in the project root (or provide full path)
- Add `google-credentials.json` to `.gitignore` (never commit credentials!)

### Step 6: Install Dependencies

```bash
cd backend
venv\Scripts\activate
pip install google-cloud-speech
```

### Step 7: Test

Start the backend:
```bash
python app.py
```

You should see: "Google Cloud Speech-to-Text client initialized successfully"

## Alternative: Use Environment Variable

Instead of `GOOGLE_CLOUD_CREDENTIALS_JSON`, you can set:
```bash
set GOOGLE_APPLICATION_CREDENTIALS=C:\path\to\google-credentials.json
```

## Free Tier Limits

- **60 minutes of audio per month** (free)
- After that, pay-as-you-go pricing
- See: https://cloud.google.com/speech-to-text/pricing

## Troubleshooting

### "Permission denied" error
- Make sure the service account has "Cloud Speech Client" role
- Check that credentials JSON file path is correct

### "API not enabled" error
- Go to Google Cloud Console
- Enable "Cloud Speech-to-Text API"

### "Credentials not found" error
- Check `GOOGLE_CLOUD_CREDENTIALS_JSON` path in .env
- Or set `GOOGLE_APPLICATION_CREDENTIALS` environment variable

## Switching Between Engines

In `.env`:
- `STT_ENGINE=google` - Use Google Cloud (requires internet, fast)
- `STT_ENGINE=whisper` - Use Whisper (offline, slower, requires Python 3.10-3.13)

