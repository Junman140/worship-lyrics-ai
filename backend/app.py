"""Flask API server for Worship Lyrics AI."""
from flask import Flask, jsonify, request
from flask_cors import CORS
import threading
from config import FLASK_HOST, FLASK_PORT, FLASK_DEBUG
from stt_engine import STTEngine
from lyric_matcher import LyricMatcher
from online_fallback import OnlineFallback

app = Flask(__name__)
CORS(app)  # Enable CORS for React frontend

# Initialize components
stt_engine = STTEngine()
lyric_matcher = LyricMatcher()
online_fallback = OnlineFallback()

# Global state
current_song = None
is_listening = False
latest_transcription = None
latest_match = None


@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'listening': is_listening,
        'songs_loaded': len(lyric_matcher.song_index)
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
        if stt_engine.engine == 'google' and stt_engine.google_client is None:
            return jsonify({
                'status': 'error',
                'message': 'Google Cloud Speech-to-Text not configured. Set GOOGLE_CLOUD_CREDENTIALS_JSON in .env'
            }), 500
        elif stt_engine.engine == 'whisper' and stt_engine.model is None:
            return jsonify({
                'status': 'error',
                'message': 'Whisper not installed. Please install with: pip install openai-whisper'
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
    
    for song in lyric_matcher.metadata.get('songs', []):
        songs.append({
            'id': song['id'],
            'title': song['title'],
            'artist': song.get('artist', '')
        })
    
    return jsonify({
        'songs': songs,
        'total': len(songs)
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


if __name__ == '__main__':
    print(f"Starting Flask server on {FLASK_HOST}:{FLASK_PORT}")
    print(f"Debug mode: {FLASK_DEBUG}")
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=FLASK_DEBUG)

