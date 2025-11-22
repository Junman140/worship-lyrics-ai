"""Configuration management for the backend."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base directory (parent of backend)
BASE_DIR = Path(__file__).parent.parent

# STT Configuration
# Options: 'whisper' (offline) or 'google' (online, requires credentials)
STT_ENGINE = os.getenv('STT_ENGINE', 'whisper')  # Default to whisper for offline-first
WHISPER_MODEL = os.getenv('WHISPER_MODEL', 'base')  # base, small, medium, large
CONFIDENCE_THRESHOLD = int(os.getenv('CONFIDENCE_THRESHOLD', '75'))

# Google Cloud Speech-to-Text
GOOGLE_CLOUD_PROJECT_ID = os.getenv('GOOGLE_CLOUD_PROJECT_ID', '')
GOOGLE_CLOUD_CREDENTIALS_JSON = os.getenv('GOOGLE_CLOUD_CREDENTIALS_JSON', '')  # Path to credentials JSON file
GOOGLE_CLOUD_LANGUAGE_CODE = os.getenv('GOOGLE_CLOUD_LANGUAGE_CODE', 'en-US')

# Online Fallback (disabled by default - requires Genius API setup)
GENIUS_API_KEY = os.getenv('GENIUS_API_KEY', '')
ENABLE_ONLINE_FALLBACK = os.getenv('ENABLE_ONLINE_FALLBACK', 'false').lower() == 'true'

# Audio Configuration
AUDIO_DEVICE_INDEX = int(os.getenv('AUDIO_DEVICE_INDEX', '0'))
SAMPLE_RATE = int(os.getenv('SAMPLE_RATE', '16000'))
CHUNK_DURATION_SECONDS = int(os.getenv('CHUNK_DURATION_SECONDS', '3'))

# Flask Server
FLASK_HOST = os.getenv('FLASK_HOST', '127.0.0.1')
FLASK_PORT = int(os.getenv('FLASK_PORT', '5000'))
FLASK_DEBUG = os.getenv('FLASK_DEBUG', 'false').lower() == 'true'

# Paths
SONGS_LIBRARY_PATH = BASE_DIR / os.getenv('SONGS_LIBRARY_PATH', 'songs_library')
METADATA_PATH = BASE_DIR / os.getenv('METADATA_PATH', 'config/songs_metadata.json')

# Ensure directories exist
SONGS_LIBRARY_PATH.mkdir(exist_ok=True)
METADATA_PATH.parent.mkdir(exist_ok=True)

