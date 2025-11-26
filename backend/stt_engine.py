"""Speech-to-Text engine using Hugging Face Whisper and pyannote for Voice Activity Detection."""
import threading
import numpy as np
import sounddevice as sd
import torch
import torchaudio
from typing import Optional, Callable
from config import (
    STT_ENGINE, WHISPER_MODEL, SAMPLE_RATE, CHUNK_DURATION_SECONDS, 
    AUDIO_DEVICE_INDEX, HUGGINGFACE_TOKEN, ENABLE_VAD, PYANNOTE_MODEL
)

# Try to import Hugging Face Whisper (transformers)
try:
    from transformers import WhisperProcessor, WhisperForConditionalGeneration
    HF_WHISPER_AVAILABLE = True
except ImportError:
    HF_WHISPER_AVAILABLE = False
    print("Warning: Hugging Face Whisper not installed. Install with: pip install transformers")

# Try to import OpenAI Whisper (fallback)
try:
    import whisper
    OPENAI_WHISPER_AVAILABLE = True
except ImportError:
    OPENAI_WHISPER_AVAILABLE = False

# Try to import pyannote for Voice Activity Detection
# Note: May fail due to version compatibility issues - VAD is optional
try:
    from pyannote.audio import Pipeline
    from pyannote.audio.pipelines import VoiceActivityDetection
    from pyannote.audio import Model as PyAnnoteModel
    PYANNOTE_AVAILABLE = True
except (ImportError, AttributeError, RuntimeError) as e:
    PYANNOTE_AVAILABLE = False
    # Don't print warning - VAD is optional and may fail due to version compatibility


class STTEngine:
    """Speech-to-Text engine using Hugging Face Whisper for transcription."""
    
    def __init__(self, engine: str = None):
        """Initialize STT engine with specified engine."""
        self.engine = engine or STT_ENGINE
        self.hf_model = None
        self.hf_processor = None
        self.openai_model = None
        self.vad_pipeline = None
        self.is_recording = False
        self.audio_buffer = []
        self.callback = None
        self.thread = None
        
        # Initialize transcription model
        if self.engine == 'huggingface':
            self._init_hf_whisper()
            # Fallback to OpenAI Whisper if HF fails
            if self.hf_model is None and OPENAI_WHISPER_AVAILABLE:
                print("Hugging Face Whisper failed. Trying OpenAI Whisper as fallback...")
                self.engine = 'whisper'
                self._init_openai_whisper()
        elif self.engine == 'whisper':
            self._init_openai_whisper()
            # Fallback to HF if OpenAI Whisper fails
            if self.openai_model is None and HF_WHISPER_AVAILABLE:
                print("OpenAI Whisper failed. Trying Hugging Face Whisper as fallback...")
                self.engine = 'huggingface'
                self._init_hf_whisper()
        else:
            print(f"Unknown STT engine: {self.engine}. Defaulting to Hugging Face Whisper.")
            self.engine = 'huggingface'
            self._init_hf_whisper()
            if self.hf_model is None:
                print("Hugging Face Whisper failed. Trying OpenAI Whisper...")
                self.engine = 'whisper'
                self._init_openai_whisper()
        
        # Initialize Voice Activity Detection (optional)
        if ENABLE_VAD:
            self._init_vad()
    
    def _init_hf_whisper(self):
        """Initialize Hugging Face Whisper model."""
        if not HF_WHISPER_AVAILABLE:
            print("Hugging Face Whisper not available. Install with: pip install transformers")
            return
        
        try:
            model_name = WHISPER_MODEL if '/' in WHISPER_MODEL else f"openai/whisper-{WHISPER_MODEL}"
            print(f"Loading Hugging Face Whisper model: {model_name}")
            print("Note: First time loading may download the model (this can take a few minutes)")
            
            # Use token if provided
            token = HUGGINGFACE_TOKEN if HUGGINGFACE_TOKEN else None
            
            self.hf_processor = WhisperProcessor.from_pretrained(model_name, token=token)
            self.hf_model = WhisperForConditionalGeneration.from_pretrained(model_name, token=token)
            
            # Move to GPU if available
            if torch.cuda.is_available():
                self.hf_model = self.hf_model.to(torch.device("cuda"))
                print("Using GPU for transcription")
            else:
                print("Using CPU for transcription")
            
            print(f"Hugging Face Whisper model '{model_name}' loaded successfully (offline mode)")
        except Exception as e:
            print(f"Error loading Hugging Face Whisper model: {e}")
            self.hf_model = None
            self.hf_processor = None
    
    def _init_openai_whisper(self):
        """Initialize OpenAI Whisper model (fallback)."""
        if not OPENAI_WHISPER_AVAILABLE:
            print("OpenAI Whisper not available. Install with: pip install openai-whisper")
            print("Note: OpenAI Whisper requires Python 3.10-3.13")
            return
        
        try:
            model_name = WHISPER_MODEL.split('/')[-1] if '/' in WHISPER_MODEL else WHISPER_MODEL
            model_name = model_name.replace('whisper-', '')  # Remove 'whisper-' prefix if present
            
            print(f"Loading OpenAI Whisper model: {model_name}")
            print("Note: First time loading may download the model (this can take a few minutes)")
            self.openai_model = whisper.load_model(model_name)
            print(f"OpenAI Whisper model '{model_name}' loaded successfully (offline mode)")
        except Exception as e:
            print(f"Error loading OpenAI Whisper model: {e}")
            if "Python version" in str(e) or "numba" in str(e).lower():
                print("Hint: OpenAI Whisper requires Python 3.10-3.13")
            self.openai_model = None
    
    def _init_vad(self):
        """Initialize Voice Activity Detection using pyannote."""
        if not PYANNOTE_AVAILABLE or not ENABLE_VAD:
            return
        
        try:
            print("Initializing pyannote Voice Activity Detection...")
            token = HUGGINGFACE_TOKEN if HUGGINGFACE_TOKEN else None
            
            # Load segmentation model for VAD
            segmentation_model = PyAnnoteModel.from_pretrained(
                "pyannote/segmentation-3.0",
                use_auth_token=token
            )
            
            # Create VAD pipeline
            vad_pipeline = VoiceActivityDetection(segmentation=segmentation_model)
            HYPER_PARAMETERS = {
                "min_duration_on": 0.0,  # Remove speech regions shorter than this
                "min_duration_off": 0.0  # Fill non-speech regions shorter than this
            }
            vad_pipeline.instantiate(HYPER_PARAMETERS)
            self.vad_pipeline = vad_pipeline
            
            print("Voice Activity Detection initialized successfully")
        except Exception as e:
            print(f"Error initializing VAD: {e}")
            print("Continuing without VAD - all audio will be processed")
            self.vad_pipeline = None
    
    def _has_speech(self, audio_data: np.ndarray, sample_rate: int) -> bool:
        """Check if audio contains speech using VAD."""
        if self.vad_pipeline is None:
            # No VAD - assume all audio has speech
            return True
        
        try:
            # Convert to torch tensor format expected by pyannote
            audio_tensor = torch.from_numpy(audio_data).float()
            if len(audio_tensor.shape) == 1:
                audio_tensor = audio_tensor.unsqueeze(0)  # Add channel dimension
            
            # Run VAD
            vad_result = self.vad_pipeline({"waveform": audio_tensor, "sample_rate": sample_rate})
            
            # Check if there are any speech segments
            return len(vad_result) > 0
        except Exception as e:
            print(f"Error in VAD: {e}")
            return True  # Default to processing if VAD fails
    
    def transcribe_audio(self, audio_data: np.ndarray, sample_rate: int = None) -> dict:
        """Transcribe audio data to text."""
        if sample_rate is None:
            sample_rate = SAMPLE_RATE
        
        # Check for speech first if VAD is enabled
        if not self._has_speech(audio_data, sample_rate):
            return {
                'text': '',
                'language': 'en',
                'confidence': 0.0,
                'segments': []
            }
        
        if self.engine == 'huggingface':
            return self._transcribe_hf_whisper(audio_data, sample_rate)
        elif self.engine == 'whisper':
            return self._transcribe_openai_whisper(audio_data, sample_rate)
        else:
            return {
                'text': '',
                'language': 'en',
                'confidence': 0.0,
                'segments': []
            }
    
    def _transcribe_hf_whisper(self, audio_data: np.ndarray, sample_rate: int) -> dict:
        """Transcribe using Hugging Face Whisper."""
        if not HF_WHISPER_AVAILABLE or self.hf_model is None or self.hf_processor is None:
            return {
                'text': '',
                'language': 'en',
                'confidence': 0.0,
                'segments': []
            }
        
        try:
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
            
            # Resample if needed (Whisper expects 16kHz)
            if sample_rate != 16000:
                audio_tensor = torch.from_numpy(audio_data).float()
                resampler = torchaudio.transforms.Resample(sample_rate, 16000)
                audio_tensor = resampler(audio_tensor)
                audio_data = audio_tensor.numpy()
                sample_rate = 16000
            
            # Process audio
            inputs = self.hf_processor(audio_data, sampling_rate=sample_rate, return_tensors="pt")
            
            # Move to same device as model
            device = next(self.hf_model.parameters()).device
            inputs = {k: v.to(device) for k, v in inputs.items()}
            
            # Generate transcription
            with torch.no_grad():
                generated_ids = self.hf_model.generate(inputs["input_features"], language="en")
            
            # Decode
            transcription = self.hf_processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
            
            # Estimate confidence (simple heuristic - could be improved)
            confidence = 80.0 if len(transcription.strip()) > 0 else 0.0
            
            return {
                'text': transcription.strip(),
                'language': 'en',
                'confidence': confidence,
                'segments': []
            }
        except Exception as e:
            print(f"Error in Hugging Face Whisper transcription: {e}")
            return {
                'text': '',
                'language': 'en',
                'confidence': 0.0,
                'segments': []
            }
    
    def _transcribe_openai_whisper(self, audio_data: np.ndarray, sample_rate: int) -> dict:
        """Transcribe using OpenAI Whisper."""
        if not OPENAI_WHISPER_AVAILABLE or self.openai_model is None:
            return {
                'text': '',
                'language': 'en',
                'confidence': 0.0,
                'segments': []
            }
        
        try:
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
            
            # Transcribe using OpenAI Whisper
            result = self.openai_model.transcribe(audio_data, language='en', fp16=False)
            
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
            print(f"Error in OpenAI Whisper transcription: {e}")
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
                
                # Only process if there's significant audio (basic threshold)
                if np.max(np.abs(audio_chunk)) > 0.01:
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
