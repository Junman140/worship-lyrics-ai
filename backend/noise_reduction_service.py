"""Noise reduction service for audio processing."""
import numpy as np
from pathlib import Path
from typing import Optional, Tuple
import torch

# Try to import noise reduction libraries
try:
    import noisereduce as nr
    NOISEREDUCE_AVAILABLE = True
except ImportError:
    NOISEREDUCE_AVAILABLE = False
    print("Warning: noisereduce not installed. Install with: pip install noisereduce")

try:
    import soundfile as sf
    SOUNDFILE_AVAILABLE = True
except ImportError:
    SOUNDFILE_AVAILABLE = False
    print("Warning: soundfile not installed. Install with: pip install soundfile")

try:
    import librosa
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False

try:
    from pydub import AudioSegment
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False
    AudioSegment = None

# Try to import pyannote for VAD (from stt_engine)
# Note: VAD is optional - noise reduction works fine without it
try:
    from pyannote.audio import Pipeline
    from pyannote.audio.pipelines import VoiceActivityDetection
    from pyannote.audio import Model as PyAnnoteModel
    PYANNOTE_AVAILABLE = True
except (ImportError, AttributeError, RuntimeError) as e:
    PYANNOTE_AVAILABLE = False
    # Don't print warning - VAD is optional and may fail due to version compatibility issues

from config import (
    NOISE_REDUCTION_UPLOAD_DIR,
    NOISE_REDUCTION_OUTPUT_DIR,
    HUGGINGFACE_TOKEN,
    ENABLE_VAD
)


class NoiseReductionService:
    """Service for reducing noise in audio files."""
    
    def __init__(self):
        """Initialize noise reduction service."""
        self.vad_pipeline = None
        
        # Initialize VAD if available and enabled
        if PYANNOTE_AVAILABLE and ENABLE_VAD:
            self._init_vad()
    
    def _init_vad(self):
        """Initialize Voice Activity Detection using pyannote."""
        try:
            token = HUGGINGFACE_TOKEN if HUGGINGFACE_TOKEN else None
            
            # Load segmentation model for VAD
            segmentation_model = PyAnnoteModel.from_pretrained(
                "pyannote/segmentation-3.0",
                use_auth_token=token
            )
            
            # Create VAD pipeline
            vad_pipeline = VoiceActivityDetection(segmentation=segmentation_model)
            HYPER_PARAMETERS = {
                "min_duration_on": 0.0,
                "min_duration_off": 0.0
            }
            vad_pipeline.instantiate(HYPER_PARAMETERS)
            self.vad_pipeline = vad_pipeline
            
            print("Noise reduction service: VAD initialized successfully")
        except Exception as e:
            print(f"Noise reduction service: VAD initialization failed: {e}")
            self.vad_pipeline = None
    
    def _identify_speech_segments(self, audio_array: np.ndarray, sample_rate: int) -> Optional[list]:
        """Identify speech segments using pyannote VAD."""
        if self.vad_pipeline is None:
            return None
        
        try:
            # Convert to torch tensor format expected by pyannote
            audio_tensor = torch.from_numpy(audio_array).float()
            if len(audio_tensor.shape) == 1:
                audio_tensor = audio_tensor.unsqueeze(0)  # Add channel dimension
            
            # Run VAD
            vad_result = self.vad_pipeline({"waveform": audio_tensor, "sample_rate": sample_rate})
            
            # Extract speech segments as list of (start, end) tuples
            segments = []
            for segment in vad_result:
                segments.append((segment.start, segment.end))
            
            return segments
        except Exception as e:
            print(f"Error in VAD: {e}")
            return None
    
    def _load_audio(self, audio_path: Path) -> Tuple[np.ndarray, int]:
        """Load audio file and return as numpy array with sample rate."""
        try:
            # Try soundfile first (works with WAV, FLAC, OGG)
            if SOUNDFILE_AVAILABLE:
                try:
                    audio_array, sample_rate = sf.read(str(audio_path), dtype='float32')
                    # Convert to mono if stereo
                    if len(audio_array.shape) > 1:
                        audio_array = np.mean(audio_array, axis=1)
                    return audio_array, sample_rate
                except Exception as e:
                    # soundfile might not support this format, try other methods
                    pass
            
            # Try librosa if available (better format support)
            if LIBROSA_AVAILABLE:
                audio_array, sample_rate = librosa.load(str(audio_path), sr=None, mono=True)
                return audio_array, sample_rate
            
            # Fallback to pydub if available
            if PYDUB_AVAILABLE and AudioSegment:
                audio = AudioSegment.from_file(str(audio_path))
                # Convert to mono if needed
                if audio.channels > 1:
                    audio = audio.set_channels(1)
                
                # Convert to numpy array
                audio_array = np.array(audio.get_array_of_samples(), dtype=np.float32)
                
                # Normalize to [-1, 1] range
                if audio_array.max() > 1.0:
                    audio_array = audio_array / (2 ** (audio.sample_width * 8 - 1))
                
                return audio_array, audio.frame_rate
            
            raise ValueError("No audio loading library available. Please install soundfile, librosa, or pydub with audioop support.")
        except Exception as e:
            raise ValueError(f"Failed to load audio file: {e}")
    
    def _save_audio(self, audio_array: np.ndarray, sample_rate: int, output_path: Path, format: str = 'wav'):
        """Save audio array to file."""
        try:
            # Try soundfile first (preferred, works with WAV, FLAC, OGG)
            if SOUNDFILE_AVAILABLE:
                try:
                    sf.write(str(output_path), audio_array, sample_rate)
                    return
                except Exception as e:
                    # soundfile might not support this format, try other methods
                    if format.lower() == 'wav':
                        # soundfile should support WAV, so re-raise the error
                        raise
                    # For other formats, fall through to other methods
                    pass
            
            # Fallback to pydub if available
            if PYDUB_AVAILABLE and AudioSegment:
                # Normalize audio array to int16 range
                audio_int16 = (audio_array * 32767).astype(np.int16)
                audio_segment = AudioSegment(
                    audio_int16.tobytes(),
                    frame_rate=sample_rate,
                    sample_width=2,
                    channels=1
                )
                audio_segment.export(str(output_path), format=format)
                return
            
            raise ValueError("No audio saving library available. Please install soundfile or pydub with audioop support.")
        except Exception as e:
            raise ValueError(f"Failed to save audio file: {e}")
    
    def _apply_noise_reduction(self, audio_array: np.ndarray, sample_rate: int, 
                              noise_profile: Optional[np.ndarray] = None, 
                              aggressive: bool = False) -> np.ndarray:
        """Apply noise reduction to audio array."""
        if not NOISEREDUCE_AVAILABLE:
            raise RuntimeError("noisereduce library not installed")
        
        try:
            # Use stationary noise reduction if noise profile provided
            if noise_profile is not None:
                # Estimate noise from provided profile
                reduced_audio = nr.reduce_noise(
                    y=audio_array,
                    sr=sample_rate,
                    stationary=True,
                    prop_decrease=0.8 if aggressive else 0.6
                )
            else:
                # Automatic noise reduction (estimates noise from audio itself)
                reduced_audio = nr.reduce_noise(
                    y=audio_array,
                    sr=sample_rate,
                    stationary=False,
                    prop_decrease=0.8 if aggressive else 0.6
                )
            
            # Normalize output to prevent clipping
            max_val = np.max(np.abs(reduced_audio))
            if max_val > 1.0:
                reduced_audio = reduced_audio / max_val
            
            return reduced_audio
        except Exception as e:
            raise RuntimeError(f"Failed to apply noise reduction: {e}")
    
    def reduce_noise(self, audio_path: Path, output_path: Path, aggressive: bool = False) -> dict:
        """
        Main processing function to reduce noise in audio file.
        
        Args:
            audio_path: Path to input audio file
            output_path: Path to save processed audio file
            aggressive: Whether to use aggressive noise reduction
        
        Returns:
            dict with processing results and metadata
        """
        if not NOISEREDUCE_AVAILABLE:
            raise RuntimeError("noisereduce library not installed. Install with: pip install noisereduce")
        
        # Load audio
        audio_array, sample_rate = self._load_audio(audio_path)
        original_length = len(audio_array) / sample_rate
        
        # Identify speech segments using VAD (optional)
        speech_segments = self._identify_speech_segments(audio_array, sample_rate)
        
        # Build noise profile from non-speech segments if VAD available
        noise_profile = None
        if speech_segments:
            # Create mask for non-speech segments
            non_speech_samples = []
            time_points = np.arange(len(audio_array)) / sample_rate
            
            for i, (start, end) in enumerate(speech_segments):
                # Get samples before speech segment
                if i == 0:
                    non_speech_mask = time_points < start
                    if np.any(non_speech_mask):
                        non_speech_samples.extend(audio_array[non_speech_mask])
                else:
                    # Get samples between previous and current speech segment
                    prev_end = speech_segments[i-1][1]
                    non_speech_mask = (time_points >= prev_end) & (time_points < start)
                    if np.any(non_speech_mask):
                        non_speech_samples.extend(audio_array[non_speech_mask])
            
            # Get samples after last speech segment
            if speech_segments:
                last_end = speech_segments[-1][1]
                non_speech_mask = time_points >= last_end
                if np.any(non_speech_mask):
                    non_speech_samples.extend(audio_array[non_speech_mask])
            
            if non_speech_samples:
                noise_profile = np.array(non_speech_samples[:sample_rate])  # Use first second of noise
        
        # Apply noise reduction
        reduced_audio = self._apply_noise_reduction(
            audio_array,
            sample_rate,
            noise_profile=noise_profile,
            aggressive=aggressive
        )
        
        # Post-processing: normalize levels
        max_val = np.max(np.abs(reduced_audio))
        if max_val > 0:
            reduced_audio = reduced_audio / max_val
        
        # Save processed audio
        output_format = output_path.suffix[1:] if output_path.suffix else 'wav'
        self._save_audio(reduced_audio, sample_rate, output_path, format=output_format)
        
        return {
            'success': True,
            'input_file': str(audio_path),
            'output_file': str(output_path),
            'original_length': original_length,
            'sample_rate': sample_rate,
            'speech_segments_detected': len(speech_segments) if speech_segments else 0,
            'format': output_format
        }


if __name__ == '__main__':
    # Test noise reduction service
    print("Noise reduction service - Dependency check:")
    print(f"  ✓ noisereduce: {NOISEREDUCE_AVAILABLE}")
    print(f"  ✓ soundfile: {SOUNDFILE_AVAILABLE}")
    print(f"  ✓ librosa: {LIBROSA_AVAILABLE} (optional)")
    print(f"  ✓ pydub: {PYDUB_AVAILABLE} (optional)")
    
    try:
        service = NoiseReductionService()
        print(f"\n✓ Service initialized successfully")
        print(f"  ✓ VAD available: {service.vad_pipeline is not None}")
    except Exception as e:
        print(f"\n✗ Service initialization failed: {e}")
        print("Note: Service will still work for noise reduction, VAD is optional")

