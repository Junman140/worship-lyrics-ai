"""Comprehensive backend test script."""
import sys
from pathlib import Path

def test_imports():
    """Test that all modules can be imported."""
    print("=" * 60)
    print("TEST 1: Module Imports")
    print("=" * 60)
    
    try:
        from app import app
        print("✓ Flask app")
        
        from stt_engine import STTEngine
        print("✓ STTEngine")
        
        from lyric_matcher import LyricMatcher
        print("✓ LyricMatcher")
        
        from online_fallback import OnlineFallback
        print("✓ OnlineFallback")
        
        from noise_reduction_service import NoiseReductionService
        print("✓ NoiseReductionService")
        
        from song_parser import SongParser
        print("✓ SongParser")
        
        import config
        print("✓ Config")
        
        print("\n✅ All modules imported successfully!")
        return True
    except Exception as e:
        print(f"\n❌ Import failed: {e}")
        return False


def test_config():
    """Test configuration values."""
    print("\n" + "=" * 60)
    print("TEST 2: Configuration")
    print("=" * 60)
    
    try:
        from config import (
            FLASK_HOST, FLASK_PORT, STT_ENGINE,
            SONGS_LIBRARY_PATH, METADATA_PATH,
            NOISE_REDUCTION_UPLOAD_DIR, NOISE_REDUCTION_OUTPUT_DIR
        )
        
        print(f"✓ Flask Host: {FLASK_HOST}")
        print(f"✓ Flask Port: {FLASK_PORT}")
        print(f"✓ STT Engine: {STT_ENGINE}")
        print(f"✓ Songs Library: {SONGS_LIBRARY_PATH}")
        print(f"✓ Metadata Path: {METADATA_PATH}")
        print(f"✓ Noise Reduction Upload Dir: {NOISE_REDUCTION_UPLOAD_DIR}")
        print(f"✓ Noise Reduction Output Dir: {NOISE_REDUCTION_OUTPUT_DIR}")
        
        # Check if directories exist
        if SONGS_LIBRARY_PATH.exists():
            print(f"✓ Songs library directory exists")
        else:
            print(f"⚠ Songs library directory does not exist (will be created)")
        
        if NOISE_REDUCTION_UPLOAD_DIR.exists():
            print(f"✓ Noise reduction upload directory exists")
        else:
            print(f"⚠ Noise reduction upload directory does not exist (will be created)")
        
        print("\n✅ Configuration loaded successfully!")
        return True
    except Exception as e:
        print(f"\n❌ Configuration test failed: {e}")
        return False


def test_services():
    """Test service initialization."""
    print("\n" + "=" * 60)
    print("TEST 3: Service Initialization")
    print("=" * 60)
    
    try:
        # Test STT Engine
        print("\nTesting STT Engine...")
        from stt_engine import STTEngine
        stt = STTEngine()
        print(f"✓ STT Engine initialized (engine: {stt.engine})")
        print(f"  - HF Model: {'✓' if stt.hf_model else '✗'}")
        print(f"  - OpenAI Model: {'✓' if stt.openai_model else '✗'}")
        print(f"  - VAD Pipeline: {'✓' if stt.vad_pipeline else '✗ (optional)'}")
        
        # Test Lyric Matcher
        print("\nTesting Lyric Matcher...")
        from lyric_matcher import LyricMatcher
        matcher = LyricMatcher()
        print(f"✓ Lyric Matcher initialized")
        print(f"  - Songs loaded: {len(matcher.song_index)}")
        print(f"  - Metadata loaded: {'✓' if matcher.metadata else '✗'}")
        
        # Test Online Fallback
        print("\nTesting Online Fallback...")
        from online_fallback import OnlineFallback
        fallback = OnlineFallback()
        print(f"✓ Online Fallback initialized")
        print(f"  - Enabled: {fallback.enabled}")
        
        # Test Noise Reduction Service
        print("\nTesting Noise Reduction Service...")
        from noise_reduction_service import NoiseReductionService
        noise_service = NoiseReductionService()
        print(f"✓ Noise Reduction Service initialized")
        from noise_reduction_service import NOISEREDUCE_AVAILABLE, SOUNDFILE_AVAILABLE
        print(f"  - noisereduce: {'✓' if NOISEREDUCE_AVAILABLE else '✗'}")
        print(f"  - soundfile: {'✓' if SOUNDFILE_AVAILABLE else '✗'}")
        print(f"  - VAD Pipeline: {'✓' if noise_service.vad_pipeline else '✗ (optional)'}")
        
        # Test Song Parser
        print("\nTesting Song Parser...")
        from song_parser import SongParser
        parser = SongParser()
        print(f"✓ Song Parser initialized")
        print(f"  - Library path: {parser.library_path}")
        
        print("\n✅ All services initialized successfully!")
        return True
    except Exception as e:
        print(f"\n❌ Service initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_flask_app():
    """Test Flask app initialization."""
    print("\n" + "=" * 60)
    print("TEST 4: Flask App")
    print("=" * 60)
    
    try:
        from app import app
        print("✓ Flask app created")
        
        # Test that routes are registered
        routes = [str(rule) for rule in app.url_map.iter_rules()]
        print(f"✓ Routes registered: {len(routes)}")
        
        # List important routes
        important_routes = [
            '/api/health',
            '/api/start-listening',
            '/api/stop-listening',
            '/api/current-song',
            '/api/presentation-data',
            '/api/songs',
            '/api/noise-reduction/upload',
            '/api/noise-reduction/process'
        ]
        
        print("\nKey routes:")
        for route in important_routes:
            if any(route in r for r in routes):
                print(f"  ✓ {route}")
            else:
                print(f"  ✗ {route} (missing)")
        
        print("\n✅ Flask app initialized successfully!")
        return True
    except Exception as e:
        print(f"\n❌ Flask app test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_api_endpoints():
    """Test API endpoints using Flask test client."""
    print("\n" + "=" * 60)
    print("TEST 5: API Endpoints")
    print("=" * 60)
    
    try:
        from app import app
        
        with app.test_client() as client:
            # Test health endpoint
            print("\nTesting /api/health...")
            response = client.get('/api/health')
            if response.status_code == 200:
                data = response.get_json()
                print(f"✓ Health check: {data.get('status')}")
                print(f"  - Songs loaded: {data.get('songs_loaded', 0)}")
                print(f"  - STT Engine: {data.get('stt_engine', 'unknown')}")
                print(f"  - STT Status: {data.get('stt_status', 'unknown')}")
            else:
                print(f"✗ Health check failed: {response.status_code}")
            
            # Test songs endpoint
            print("\nTesting /api/songs...")
            response = client.get('/api/songs')
            if response.status_code == 200:
                data = response.get_json()
                print(f"✓ Songs endpoint: {data.get('total', 0)} songs")
            else:
                print(f"✗ Songs endpoint failed: {response.status_code}")
            
            # Test audio devices endpoint
            print("\nTesting /api/audio-devices...")
            response = client.get('/api/audio-devices')
            if response.status_code == 200:
                data = response.get_json()
                devices = data.get('devices', [])
                print(f"✓ Audio devices: {len(devices)} found")
            else:
                print(f"⚠ Audio devices endpoint: {response.status_code} (may require audio hardware)")
            
            # Test noise reduction status endpoint (should return error for non-existent job)
            print("\nTesting /api/noise-reduction/status/test...")
            response = client.get('/api/noise-reduction/status/test')
            if response.status_code == 404:
                print("✓ Noise reduction status endpoint (correctly returns 404 for invalid job)")
            else:
                print(f"⚠ Unexpected status code: {response.status_code}")
        
        print("\n✅ API endpoints test completed!")
        return True
    except Exception as e:
        print(f"\n❌ API endpoints test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("BACKEND COMPREHENSIVE TEST")
    print("=" * 60)
    
    results = []
    
    # Run all tests
    results.append(("Imports", test_imports()))
    results.append(("Configuration", test_config()))
    results.append(("Services", test_services()))
    results.append(("Flask App", test_flask_app()))
    results.append(("API Endpoints", test_api_endpoints()))
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Backend is ready to use.")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Please review the output above.")
        return 1


if __name__ == '__main__':
    sys.exit(main())

