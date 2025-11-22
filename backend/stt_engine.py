"""Speech-to-Text engine supporting Whisper and Google Cloud Speech-to-Text."""
import threading
import numpy as np
import sounddevice as sd
import io
from typing import Optional, Callable
from config import (
    STT_ENGINE, WHISPER_MODEL, SAMPLE_RATE, CHUNK_DURATION_SECONDS, 
    AUDIO_DEVICE_INDEX, GOOGLE_CLOUD_PROJECT_ID, GOOGLE_CLOUD_CREDENTIALS_JSON,
    GOOGLE_CLOUD_LANGUAGE_CODE
)

# Try to import whisper, make it optional
try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False

# Try to import Google Cloud Speech
try:
    from google.cloud import speech
    from google.oauth2 import service_account
    GOOGLE_SPEECH_AVAILABLE = True
except ImportError:
    GOOGLE_SPEECH_AVAILABLE = False
    print("Warning: Google Cloud Speech-to-Text not installed.")
    print("Install with: pip install google-cloud-speech")


class STTEngine:
    """Speech-to-Text engine for audio transcription."""
    
    def __init__(self, engine: str = None):
        """Initialize STT engine with specified engine."""
        self.engine = engine or STT_ENGINE
        self.model = None
        self.google_client = None
        self.is_recording = False
        self.audio_buffer = []
        self.callback = None
        self.thread = None
        
        # Initialize based on selected engine (try preferred, fallback if needed)
        if self.engine == 'google':
            self._init_google_speech()
            # If Google fails, try Whisper as fallback
            if self.google_client is None:
                print("Google Cloud Speech not available. Trying Whisper as fallback...")
                self.engine = 'whisper'
                self._init_whisper()
        elif self.engine == 'whisper':
            self._init_whisper()
            # If Whisper fails, try Google as fallback
            if self.model is None and GOOGLE_SPEECH_AVAILABLE:
                print("Whisper not available. Trying Google Cloud Speech as fallback...")
                self.engine = 'google'
                self._init_google_speech()
        else:
            print(f"Unknown STT engine: {self.engine}. Defaulting to Whisper.")
            self.engine = 'whisper'
            self._init_whisper()
            if self.model is None:
                print("Whisper failed. Trying Google Cloud Speech...")
                self.engine = 'google'
                self._init_google_speech()
    
    def _init_whisper(self):
        """Initialize Whisper model."""
        if not WHISPER_AVAILABLE:
            print("Whisper not available. Install with: pip install openai-whisper")
            print("Note: Whisper requires Python 3.10-3.13 for best compatibility")
            return
        
        try:
            print(f"Loading Whisper model: {WHISPER_MODEL}")
            print("Note: First time loading may download the model (this can take a few minutes)")
            self.model = whisper.load_model(WHISPER_MODEL)
            print(f"Whisper model '{WHISPER_MODEL}' loaded successfully (offline mode)")
        except Exception as e:
            print(f"Error loading Whisper model: {e}")
            if "Python version" in str(e) or "numba" in str(e).lower():
                print("Hint: Whisper may require Python 3.10-3.13. Consider using Google Cloud Speech instead.")
            self.model = None
    
    def _init_google_speech(self):
        """Initialize Google Cloud Speech-to-Text client."""
        if not GOOGLE_SPEECH_AVAILABLE:
            print("Google Cloud Speech-to-Text not available.")
            print("Install with: pip install google-cloud-speech")
            return
        
        try:
            # Set up credentials if provided
            if GOOGLE_CLOUD_CREDENTIALS_JSON:
                credentials = service_account.Credentials.from_service_account_file(
                    GOOGLE_CLOUD_CREDENTIALS_JSON
                )
                self.google_client = speech.SpeechClient(credentials=credentials)
            elif GOOGLE_CLOUD_PROJECT_ID:
                # Use default credentials from environment
                self.google_client = speech.SpeechClient()
            else:
                # Try to use default application credentials
                self.google_client = speech.SpeechClient()
            
            print("Google Cloud Speech-to-Text client initialized successfully")
        except Exception as e:
            print(f"Error initializing Google Cloud Speech: {e}")
            print("Make sure GOOGLE_CLOUD_CREDENTIALS_JSON is set in .env")
            print("Or set GOOGLE_APPLICATION_CREDENTIALS environment variable")
    
    def transcribe_audio(self, audio_data: np.ndarray, sample_rate: int = None) -> dict:
        """Transcribe audio data to text."""
        if sample_rate is None:
            sample_rate = SAMPLE_RATE
        
        if self.engine == 'google':
            return self._transcribe_google(audio_data, sample_rate)
        elif self.engine == 'whisper':
            return self._transcribe_whisper(audio_data, sample_rate)
        else:
            return {
                'text': '',
                'language': 'en',
                'confidence': 0.0,
                'segments': []
            }
    
    def _transcribe_google(self, audio_data: np.ndarray, sample_rate: int) -> dict:
        """Transcribe using Google Cloud Speech-to-Text."""
        if not GOOGLE_SPEECH_AVAILABLE or self.google_client is None:
            return {
                'text': '',
                'language': 'en',
                'confidence': 0.0,
                'segments': []
            }
        
        try:
            # Convert numpy array to bytes (WAV format)
            # Normalize audio to int16
            if audio_data.dtype != np.int16:
                # Convert float32 to int16
                if audio_data.dtype == np.float32:
                    audio_data = (audio_data * 32767).astype(np.int16)
                else:
                    audio_data = audio_data.astype(np.int16)
            
            # Create WAV file in memory
            import wave
            wav_buffer = io.BytesIO()
            with wave.open(wav_buffer, 'wb') as wav_file:
                wav_file.setnchannels(1)  # Mono
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_data.tobytes())
            
            audio_content = wav_buffer.getvalue()
            
            # Configure recognition
            config = speech.RecognitionConfig(
                encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
                sample_rate_hertz=sample_rate,
                language_code=GOOGLE_CLOUD_LANGUAGE_CODE,
                enable_automatic_punctuation=True,
            )
            
            audio = speech.RecognitionAudio(content=audio_content)
            
            # Perform recognition
            response = self.google_client.recognize(config=config, audio=audio)
            
            if response.results:
                result = response.results[0]
                alternative = result.alternatives[0]
                
                return {
                    'text': alternative.transcript.strip(),
                    'language': GOOGLE_CLOUD_LANGUAGE_CODE,
                    'confidence': alternative.confidence * 100 if alternative.confidence else 0.0,
                    'segments': []
                }
            else:
                return {
                    'text': '',
                    'language': GOOGLE_CLOUD_LANGUAGE_CODE,
                    'confidence': 0.0,
                    'segments': []
                }
        except Exception as e:
            print(f"Error in Google transcription: {e}")
            return {
                'text': '',
                'language': 'en',
                'confidence': 0.0,
                'segments': []
            }
    
    def _transcribe_whisper(self, audio_data: np.ndarray, sample_rate: int) -> dict:
        """Transcribe using Whisper."""
        if not WHISPER_AVAILABLE or self.model is None:
            return {
                'text': '',
                'language': 'en',
                'confidence': 0.0,
                'segments': []
            }
        
        # Ensure audio is float32 in range [-1, 1]
        if audio_data.dtype != np.float32:
            if audio_data.dtype == np.int16:
                audio_data = audio_data.astype(np.float32) / 32768.0
            elif audio_data.dtype == np.int32:
                audio_data = audio_data.astype(np.float32) / 2147483648.0
            else:
                audio_data = audio_data.astype(np.float32)
        
        # Normalize to [-1, 1] range
        if audio_data.max() > 1.0 or audio_data.min() < -1.0:
            audio_data = audio_data / max(abs(audio_data.max()), abs(audio_data.min()))
        
        # Transcribe using Whisper
        try:
            result = self.model.transcribe(audio_data, language='en', fp16=False)
            
            text = result['text'].strip()
            language = result.get('language', 'en')
            segments = result.get('segments', [])
            
            # Calculate average confidence from segments
            confidence = 0.0
            if segments:
                confidences = [seg.get('no_speech_prob', 0.0) for seg in segments]
                # Lower no_speech_prob means higher confidence
                confidence = (1.0 - np.mean(confidences)) * 100 if confidences else 0.0
            
            return {
                'text': text,
                'language': language,
                'confidence': confidence,
                'segments': segments
            }
        except Exception as e:
            print(f"Error in Whisper transcription: {e}")
            return {
                'text': '',
                'language': 'en',
                'confidence': 0.0,
                'segments': []
            }
    
    def audio_callback(self, indata, frames, time, status):
        """Callback for audio stream."""
        if status:
            print(f"Audio status: {status}")
        
        if self.is_recording:
            self.audio_buffer.append(indata.copy())
    
    def start_recording(self, callback: Optional[Callable] = None):
        """Start continuous audio recording."""
        if self.is_recording:
            return
        
        self.is_recording = True
        self.audio_buffer = []
        self.callback = callback
        
        # Start audio stream
        self.stream = sd.InputStream(
            device=AUDIO_DEVICE_INDEX,
            channels=1,
            samplerate=SAMPLE_RATE,
            callback=self.audio_callback,
            dtype=np.float32
        )
        self.stream.start()
        
        # Start processing thread
        self.thread = threading.Thread(target=self._process_audio_loop, daemon=True)
        self.thread.start()
    
    def stop_recording(self):
        """Stop audio recording."""
        self.is_recording = False
        if hasattr(self, 'stream'):
            self.stream.stop()
            self.stream.close()
    
    def _process_audio_loop(self):
        """Process audio chunks in a loop."""
        chunk_samples = SAMPLE_RATE * CHUNK_DURATION_SECONDS
        buffer = []
        
        while self.is_recording:
            # Collect audio for chunk duration
            while len(buffer) < chunk_samples and self.is_recording:
                if self.audio_buffer:
                    chunk = self.audio_buffer.pop(0)
                    buffer.extend(chunk.flatten())
                else:
                    import time
                    time.sleep(0.1)
            
            if len(buffer) >= chunk_samples:
                # Process chunk
                audio_chunk = np.array(buffer[:chunk_samples], dtype=np.float32)
                buffer = buffer[chunk_samples:]
                
                # Only process if there's significant audio
                if np.max(np.abs(audio_chunk)) > 0.01:  # Threshold for silence
                    try:
                        result = self.transcribe_audio(audio_chunk)
                        
                        if result['text'] and self.callback:
                            self.callback(result)
                    except Exception as e:
                        print(f"Error processing audio: {e}")
    
    def list_audio_devices(self):
        """List available audio input devices."""
        devices = sd.query_devices()
        print("\nAvailable audio input devices:")
        for i, device in enumerate(devices):
            if device['max_input_channels'] > 0:
                print(f"  [{i}] {device['name']} - {device['max_input_channels']} channel(s)")


if __name__ == '__main__':
    # Test STT engine
    engine = STTEngine()
    engine.list_audio_devices()
    
    print(f"\nUsing STT engine: {engine.engine}")
    print("\nRecording for 5 seconds...")
    results = []
    
    def on_transcription(result):
        print(f"Transcribed: {result['text']} (confidence: {result['confidence']:.1f}%)")
        results.append(result)
    
    engine.start_recording(callback=on_transcription)
    
    import time
    time.sleep(5)
    
    engine.stop_recording()
    print(f"\nTotal transcriptions: {len(results)}")
