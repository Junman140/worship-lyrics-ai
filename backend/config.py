"""Configuration management for the backend."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base directory (parent of backend)
BASE_DIR = Path(__file__).parent.parent

# STT Configuration
# Options: 'huggingface' (offline, free, recommended) or 'whisper' (openai-whisper, Python 3.10-3.13 only)
STT_ENGINE = os.getenv('STT_ENGINE', 'huggingface')  # Default to Hugging Face Whisper
WHISPER_MODEL = os.getenv('WHISPER_MODEL', 'openai/whisper-base')  # Hugging Face model name or 'base', 'small', 'medium', 'large' for openai-whisper
CONFIDENCE_THRESHOLD = int(os.getenv('CONFIDENCE_THRESHOLD', '75'))

# Hugging Face Configuration (free, offline)
# Token for accessing pyannote models and private Hugging Face models
HUGGINGFACE_TOKEN = os.getenv('HUGGINGFACE_TOKEN', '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')

# PyAnnote Configuration (Voice Activity Detection)
ENABLE_VAD = os.getenv('ENABLE_VAD', 'true').lower() == 'true'  # Use pyannote for voice activity detection
PYANNOTE_MODEL = os.getenv('PYANNOTE_MODEL', 'pyannote/speaker-diarization-3.1')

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

# Noise Reduction Service Configuration
NOISE_REDUCTION_UPLOAD_DIR = BASE_DIR / os.getenv('NOISE_REDUCTION_UPLOAD_DIR', 'backend/temp_uploads')
NOISE_REDUCTION_OUTPUT_DIR = BASE_DIR / os.getenv('NOISE_REDUCTION_OUTPUT_DIR', 'backend/temp_outputs')
MAX_UPLOAD_SIZE_MB = int(os.getenv('MAX_UPLOAD_SIZE_MB', '50'))
TEMP_FILE_CLEANUP_HOURS = int(os.getenv('TEMP_FILE_CLEANUP_HOURS', '24'))
NOISE_REDUCTION_AGGRESSIVE_DEFAULT = os.getenv('NOISE_REDUCTION_AGGRESSIVE_DEFAULT', 'false').lower() == 'true'

# Ensure noise reduction directories exist
NOISE_REDUCTION_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
NOISE_REDUCTION_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

