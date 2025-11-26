"""Flask API server for Worship Lyrics AI."""
from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
import threading
import uuid
import os
from datetime import datetime, timedelta
from pathlib import Path
from config import (
    FLASK_HOST, FLASK_PORT, FLASK_DEBUG,
    NOISE_REDUCTION_UPLOAD_DIR, NOISE_REDUCTION_OUTPUT_DIR,
    MAX_UPLOAD_SIZE_MB, TEMP_FILE_CLEANUP_HOURS
)
from stt_engine import STTEngine
from lyric_matcher import LyricMatcher
from online_fallback import OnlineFallback
from noise_reduction_service import NoiseReductionService

app = Flask(__name__)
CORS(app)  # Enable CORS for React frontend

# Initialize components
stt_engine = STTEngine()
lyric_matcher = LyricMatcher()
online_fallback = OnlineFallback()
noise_reduction_service = NoiseReductionService()

# Global state
current_song = None
is_listening = False
latest_transcription = None
latest_match = None

# Slide management state
slides_queue = []  # List of slides for current song
preview_slide_id = None  # Currently previewed slide ID
presented_slide_id = None  # Currently presented slide ID
current_song_id = None  # Currently loaded song ID

# Noise reduction job tracking
noise_reduction_jobs = {}  # job_id -> {status, input_path, output_path, error, created_at}

# Allowed audio file extensions
ALLOWED_AUDIO_EXTENSIONS = {'wav', 'mp3', 'flac', 'm4a', 'ogg', 'wma'}


@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint."""
    stt_status = 'available' if (stt_engine.hf_model or stt_engine.openai_model) else 'unavailable'
    return jsonify({
        'status': 'healthy',
        'listening': is_listening,
        'songs_loaded': len(lyric_matcher.song_index),
        'stt_engine': stt_engine.engine,
        'stt_status': stt_status
    })


@app.route('/api/start-listening', methods=['POST'])
def start_listening():
    """Start audio capture and transcription."""
    global is_listening, latest_match, latest_transcription
    
    if is_listening:
        return jsonify({'status': 'already_listening'}), 200
    
    def on_transcription(result):
        """Callback when transcription is received."""
        global latest_transcription, latest_match
        
        if result['text']:
            latest_transcription = result
            
            # Try to match lyrics
            match = lyric_matcher.get_best_match(result['text'])
            
            if match:
                latest_match = match
            else:
                # Try online fallback if enabled
                if online_fallback.enabled:
                    online_result = online_fallback.search_and_cache(result['text'])
                    if online_result:
                        # Reload matcher to include new song
                        lyric_matcher.reload_metadata()
                        match = lyric_matcher.get_best_match(result['text'])
                        if match:
                            latest_match = match
    
    try:
        # Check if STT engine is available
        if stt_engine.engine == 'huggingface' and stt_engine.hf_model is None:
            return jsonify({
                'status': 'error',
                'message': 'Hugging Face Whisper not available. Please install transformers and check HUGGINGFACE_TOKEN in .env'
            }), 500
        elif stt_engine.engine == 'whisper' and stt_engine.openai_model is None:
            return jsonify({
                'status': 'error',
                'message': 'OpenAI Whisper not installed. Please install with: pip install openai-whisper'
            }), 500
        elif not stt_engine.hf_model and not stt_engine.openai_model:
            return jsonify({
                'status': 'error',
                'message': 'No STT engine available. Please check installation and configuration.'
            }), 500
        
        stt_engine.start_recording(callback=on_transcription)
        is_listening = True
        
        return jsonify({
            'status': 'listening_started',
            'message': 'Audio capture started'
        }), 200
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.route('/api/stop-listening', methods=['POST'])
def stop_listening():
    """Stop audio capture."""
    global is_listening
    
    try:
        stt_engine.stop_recording()
        is_listening = False
        
        return jsonify({
            'status': 'listening_stopped',
            'message': 'Audio capture stopped'
        }), 200
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.route('/api/current-song', methods=['GET'])
def get_current_song():
    """Get currently detected song information."""
    global latest_match, latest_transcription, current_song
    
    # Use latest match or manually selected song
    song_info = current_song or latest_match
    
    if not song_info:
        return jsonify({
            'status': 'no_song',
            'transcription': latest_transcription['text'] if latest_transcription else None
        }), 200
    
    # Get full song data
    song_id = song_info.get('song_id')
    section = song_info.get('section')
    
    lyrics_data = lyric_matcher.get_song_lyrics(song_id, section)
    next_section = lyric_matcher.predict_next_section(song_id, section) if section else None
    
    return jsonify({
        'status': 'found',
        'song': {
            'id': song_id,
            'title': song_info.get('title'),
            'artist': song_info.get('artist'),
            'section': section,
            'matched_line': song_info.get('matched_line'),
            'confidence': song_info.get('confidence'),
            'next_section': next_section
        },
        'lyrics': lyrics_data,
        'transcription': latest_transcription['text'] if latest_transcription else None
    }), 200


@app.route('/api/presentation-data', methods=['GET'])
def get_presentation_data():
    """Get data formatted for presentation display."""
    global latest_match, current_song
    
    song_info = current_song or latest_match
    
    if not song_info:
        return jsonify({
            'status': 'no_song',
            'title': '',
            'section': '',
            'lyrics': []
        }), 200
    
    song_id = song_info.get('song_id')
    section = song_info.get('section')
    
    lyrics_data = lyric_matcher.get_song_lyrics(song_id, section)
    
    if lyrics_data:
        # Get current section lyrics
        current_lyrics = lyrics_data.get('section_lyrics', lyrics_data.get('lyrics', []))
        
        return jsonify({
            'status': 'found',
            'title': lyrics_data['title'],
            'artist': lyrics_data.get('artist', ''),
            'section': section or 'Verse 1',
            'lyrics': current_lyrics,
            'confidence': song_info.get('confidence', 0)
        }), 200
    
    return jsonify({
        'status': 'error',
        'message': 'Could not load lyrics'
    }), 500


@app.route('/api/songs', methods=['GET'])
def get_songs():
    """Get list of all songs in library."""
    songs = []
    
    # Get limit from query params (default: return all)
    limit = request.args.get('limit', type=int)
    
    for song in lyric_matcher.metadata.get('songs', []):
        songs.append({
            'id': song['id'],
            'title': song['title'],
            'artist': song.get('artist', '')
        })
        
        # Apply limit if specified
        if limit and len(songs) >= limit:
            break
    
    return jsonify({
        'songs': songs,
        'total': len(lyric_matcher.metadata.get('songs', [])),
        'returned': len(songs)
    }), 200


@app.route('/api/manual-select', methods=['POST'])
def manual_select():
    """Manually select a song."""
    global current_song
    
    data = request.get_json()
    song_id = data.get('song_id')
    section = data.get('section')
    
    if not song_id:
        return jsonify({
            'status': 'error',
            'message': 'song_id is required'
        }), 400
    
    song = lyric_matcher.get_song_by_id(song_id)
    if not song:
        return jsonify({
            'status': 'error',
            'message': 'Song not found'
        }), 404
    
    # Set as current song
    current_song = {
        'song_id': song_id,
        'title': song['title'],
        'artist': song.get('artist', ''),
        'section': section or list(song.get('sections', {}).keys())[0] if song.get('sections') else None,
        'matched_line': '',
        'confidence': 100  # Manual selection = 100% confidence
    }
    
    return jsonify({
        'status': 'selected',
        'song': current_song
    }), 200


@app.route('/api/search-songs', methods=['GET'])
def search_songs():
    """Search songs by title or artist."""
    query = request.args.get('q', '')
    
    if not query:
        return jsonify({
            'status': 'error',
            'message': 'Query parameter "q" is required'
        }), 400
    
    results = lyric_matcher.search_songs(query)
    
    return jsonify({
        'results': results,
        'count': len(results)
    }), 200


@app.route('/api/reload-metadata', methods=['POST'])
def reload_metadata():
    """Reload song metadata (useful after adding new songs)."""
    try:
        lyric_matcher.reload_metadata()
        
        return jsonify({
            'status': 'success',
            'message': 'Metadata reloaded',
            'songs_count': len(lyric_matcher.song_index)
        }), 200
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.route('/api/song-slides/<song_id>', methods=['GET'])
def get_song_slides(song_id):
    """Generate slides from a song based on lines per slide."""
    global slides_queue, current_song_id, preview_slide_id, presented_slide_id
    
    lines_per_slide = request.args.get('lines_per_slide', type=int, default=2)
    
    if lines_per_slide not in [2, 4]:
        lines_per_slide = 2
    
    song = lyric_matcher.get_song_by_id(song_id)
    if not song:
        return jsonify({
            'status': 'error',
            'message': 'Song not found'
        }), 404
    
    lyrics = song.get('lyrics', [])
    if not lyrics:
        return jsonify({
            'status': 'error',
            'message': 'Song has no lyrics'
        }), 400
    
    # Generate slides by breaking lyrics into chunks
    slides = []
    slide_number = 1
    
    for i in range(0, len(lyrics), lines_per_slide):
        slide_lines = lyrics[i:i + lines_per_slide]
        
        # Determine section for this slide
        section = 'Unknown'
        if i + 1 <= len(lyrics):
            section = lyric_matcher._find_section_for_line(song, i + 1)
        
        slide_id = f"{song_id}_slide_{slide_number}"
        
        slides.append({
            'slideId': slide_id,
            'songId': song_id,
            'slideNumber': slide_number,
            'lines': slide_lines,
            'section': section,
            'status': 'queued'
        })
        
        slide_number += 1
    
    # Update global state
    slides_queue = slides
    current_song_id = song_id
    preview_slide_id = slides[0]['slideId'] if slides else None
    presented_slide_id = None
    
    return jsonify({
        'status': 'success',
        'slides': slides,
        'song': {
            'id': song_id,
            'title': song['title'],
            'artist': song.get('artist', '')
        },
        'total_slides': len(slides),
        'lines_per_slide': lines_per_slide
    }), 200


@app.route('/api/slides/current', methods=['GET'])
def get_current_slides():
    """Get current slides queue and states."""
    global slides_queue, preview_slide_id, presented_slide_id, current_song_id
    
    # Return empty if no slides loaded yet
    if not slides_queue:
        return jsonify({
            'status': 'success',
            'slides': [],
            'preview_slide_id': None,
            'presented_slide_id': None,
            'current_song_id': None
        }), 200
    
    # Update slide statuses
    for slide in slides_queue:
        if slide['slideId'] == presented_slide_id:
            slide['status'] = 'presented'
        elif slide['slideId'] == preview_slide_id:
            slide['status'] = 'preview'
        else:
            slide['status'] = 'queued'
    
    return jsonify({
        'status': 'success',
        'slides': slides_queue,
        'preview_slide_id': preview_slide_id,
        'presented_slide_id': presented_slide_id,
        'current_song_id': current_song_id
    }), 200


@app.route('/api/slides/preview/<slide_id>', methods=['POST'])
def set_preview_slide(slide_id):
    """Set a slide as preview."""
    global preview_slide_id, slides_queue
    
    # Find slide in queue
    slide = None
    for s in slides_queue:
        if s['slideId'] == slide_id:
            slide = s
            break
    
    if not slide:
        return jsonify({
            'status': 'error',
            'message': 'Slide not found'
        }), 404
    
    preview_slide_id = slide_id
    
    return jsonify({
        'status': 'success',
        'slide': slide,
        'message': 'Slide set to preview'
    }), 200


@app.route('/api/slides/present/<slide_id>', methods=['POST'])
def present_slide(slide_id):
    """Move a slide to presentation output."""
    global presented_slide_id, preview_slide_id, slides_queue
    
    # Find slide in queue
    slide = None
    for s in slides_queue:
        if s['slideId'] == slide_id:
            slide = s
            break
    
    if not slide:
        return jsonify({
            'status': 'error',
            'message': 'Slide not found'
        }), 404
    
    presented_slide_id = slide_id
    
    # If presenting from preview, keep it in preview too (or remove based on workflow)
    # For now, we'll keep the preview as is
    
    return jsonify({
        'status': 'success',
        'slide': slide,
        'message': 'Slide presented'
    }), 200


@app.route('/api/slides/remove', methods=['POST'])
def remove_presented_slide():
    """Remove slide from presentation output (returns to preview)."""
    global presented_slide_id, preview_slide_id
    
    if not presented_slide_id:
        return jsonify({
            'status': 'error',
            'message': 'No slide currently presented'
        }), 400
    
    # Return to preview
    preview_slide_id = presented_slide_id
    presented_slide_id = None
    
    return jsonify({
        'status': 'success',
        'message': 'Slide removed from output',
        'preview_slide_id': preview_slide_id
    }), 200


@app.route('/api/audio-devices', methods=['GET'])
def get_audio_devices():
    """Get list of available audio input devices."""
    try:
        import sounddevice as sd
        devices = sd.query_devices()
        
        input_devices = []
        for i, device in enumerate(devices):
            if device['max_input_channels'] > 0:
                input_devices.append({
                    'index': i,
                    'name': device['name'],
                    'channels': device['max_input_channels'],
                    'sample_rate': device['default_samplerate']
                })
        
        return jsonify({
            'devices': input_devices
        }), 200
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_AUDIO_EXTENSIONS


def cleanup_old_files():
    """Clean up old temporary files."""
    cutoff_time = datetime.now() - timedelta(hours=TEMP_FILE_CLEANUP_HOURS)
    
    for directory in [NOISE_REDUCTION_UPLOAD_DIR, NOISE_REDUCTION_OUTPUT_DIR]:
        for file_path in directory.iterdir():
            if file_path.is_file():
                file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                if file_time < cutoff_time:
                    try:
                        file_path.unlink()
                    except Exception as e:
                        print(f"Error deleting old file {file_path}: {e}")


@app.route('/api/noise-reduction/upload', methods=['POST'])
def upload_audio_for_noise_reduction():
    """Upload audio file for noise reduction processing."""
    if 'file' not in request.files:
        return jsonify({'status': 'error', 'message': 'No file provided'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'status': 'error', 'message': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({
            'status': 'error',
            'message': f'Invalid file type. Allowed: {", ".join(ALLOWED_AUDIO_EXTENSIONS)}'
        }), 400
    
    # Check file size
    file.seek(0, os.SEEK_END)
    file_size_mb = file.tell() / (1024 * 1024)
    file.seek(0)
    
    if file_size_mb > MAX_UPLOAD_SIZE_MB:
        return jsonify({
            'status': 'error',
            'message': f'File too large. Maximum size: {MAX_UPLOAD_SIZE_MB}MB'
        }), 400
    
    # Generate job ID and save file
    job_id = str(uuid.uuid4())
    filename = secure_filename(file.filename)
    file_extension = filename.rsplit('.', 1)[1].lower()
    saved_filename = f"{job_id}.{file_extension}"
    
    input_path = NOISE_REDUCTION_UPLOAD_DIR / saved_filename
    
    try:
        file.save(str(input_path))
        
        # Create job entry
        noise_reduction_jobs[job_id] = {
            'status': 'uploaded',
            'input_path': input_path,
            'output_path': None,
            'error': None,
            'created_at': datetime.now().isoformat(),
            'filename': filename
        }
        
        return jsonify({
            'status': 'success',
            'job_id': job_id,
            'message': 'File uploaded successfully'
        }), 200
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Failed to save file: {str(e)}'
        }), 500


@app.route('/api/noise-reduction/process', methods=['POST'])
def process_noise_reduction():
    """Process uploaded audio file for noise reduction."""
    data = request.get_json()
    job_id = data.get('job_id')
    aggressive = data.get('aggressive', False)
    output_format = data.get('format', 'wav')
    
    if not job_id:
        return jsonify({'status': 'error', 'message': 'job_id is required'}), 400
    
    if job_id not in noise_reduction_jobs:
        return jsonify({'status': 'error', 'message': 'Job not found'}), 404
    
    job = noise_reduction_jobs[job_id]
    
    if job['status'] not in ['uploaded', 'failed']:
        return jsonify({
            'status': 'error',
            'message': f"Job already processed. Current status: {job['status']}"
        }), 400
    
    input_path = job['input_path']
    
    if not input_path.exists():
        job['status'] = 'failed'
        job['error'] = 'Input file not found'
        return jsonify({'status': 'error', 'message': 'Input file not found'}), 404
    
    # Validate output format
    if output_format not in ['wav', 'mp3']:
        output_format = 'wav'
    
    # Create output path
    output_filename = f"{job_id}_processed.{output_format}"
    output_path = NOISE_REDUCTION_OUTPUT_DIR / output_filename
    
    # Update job status
    job['status'] = 'processing'
    job['output_path'] = output_path
    
    def process_audio():
        """Process audio in background thread."""
        try:
            result = noise_reduction_service.reduce_noise(
                input_path,
                output_path,
                aggressive=aggressive
            )
            job['status'] = 'completed'
            job['result'] = result
        except Exception as e:
            job['status'] = 'failed'
            job['error'] = str(e)
            print(f"Error processing audio: {e}")
    
    # Start processing in background thread
    thread = threading.Thread(target=process_audio, daemon=True)
    thread.start()
    
    return jsonify({
        'status': 'processing',
        'job_id': job_id,
        'message': 'Processing started'
    }), 200


@app.route('/api/noise-reduction/status/<job_id>', methods=['GET'])
def get_noise_reduction_status(job_id):
    """Get processing status for a noise reduction job."""
    if job_id not in noise_reduction_jobs:
        return jsonify({'status': 'error', 'message': 'Job not found'}), 404
    
    job = noise_reduction_jobs[job_id]
    
    response = {
        'status': job['status'],
        'job_id': job_id,
        'created_at': job['created_at']
    }
    
    if job['status'] == 'completed':
        response['download_url'] = f'/api/noise-reduction/download/{job_id}'
        if 'result' in job:
            response['result'] = job['result']
    elif job['status'] == 'failed':
        response['error'] = job.get('error', 'Unknown error')
    
    return jsonify(response), 200


@app.route('/api/noise-reduction/download/<job_id>', methods=['GET'])
def download_processed_audio(job_id):
    """Download processed audio file."""
    if job_id not in noise_reduction_jobs:
        return jsonify({'status': 'error', 'message': 'Job not found'}), 404
    
    job = noise_reduction_jobs[job_id]
    
    if job['status'] != 'completed':
        return jsonify({
            'status': 'error',
            'message': f"Job not completed. Current status: {job['status']}"
        }), 400
    
    output_path = job['output_path']
    
    if not output_path or not output_path.exists():
        return jsonify({'status': 'error', 'message': 'Processed file not found'}), 404
    
    try:
        return send_file(
            str(output_path),
            as_attachment=True,
            download_name=job.get('filename', 'processed_audio.wav').rsplit('.', 1)[0] + output_path.suffix
        )
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Failed to send file: {str(e)}'}), 500


if __name__ == '__main__':
    # Cleanup old files on startup
    cleanup_old_files()
    
    print(f"Starting Flask server on {FLASK_HOST}:{FLASK_PORT}")
    print(f"Debug mode: {FLASK_DEBUG}")
    print(f"Noise reduction upload dir: {NOISE_REDUCTION_UPLOAD_DIR}")
    print(f"Noise reduction output dir: {NOISE_REDUCTION_OUTPUT_DIR}")
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=FLASK_DEBUG)

