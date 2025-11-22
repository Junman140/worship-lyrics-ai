# Speech-to-Text Engine Comparison

The system supports two STT engines. Choose based on your needs:

## Whisper (Offline - Default)

**Pros:**
- ✅ Works completely offline (no internet needed)
- ✅ Free forever (no API costs)
- ✅ Privacy (all processing local)
- ✅ Handles accents well
- ✅ Good for production use

**Cons:**
- ⚠️ Requires Python 3.10-3.13 (may not work with Python 3.14+)
- ⚠️ Slower (2-5 seconds processing time)
- ⚠️ Requires local processing power
- ⚠️ First-time model download (several GB)

**Best For:**
- Production environments
- Privacy-sensitive applications
- Offline/air-gapped systems
- Long-term use without API costs

## Google Cloud Speech-to-Text (Online)

**Pros:**
- ✅ Works with all Python versions (including 3.14+)
- ✅ Very fast (near real-time)
- ✅ Very accurate
- ✅ Free tier: 60 minutes/month
- ✅ Handles accents excellently

**Cons:**
- ⚠️ Requires internet connection
- ⚠️ Requires Google Cloud account setup
- ⚠️ Costs money after free tier
- ⚠️ Privacy (audio sent to Google)

**Best For:**
- Development/testing (Python 3.14)
- High-speed requirements
- When internet is reliable
- Short-term use

## Configuration

Set in `.env` file:

```env
# Use Whisper (offline)
STT_ENGINE=whisper

# OR use Google Cloud (online)
STT_ENGINE=google
```

## Automatic Fallback

The system automatically falls back if the preferred engine fails:
- If Whisper fails → tries Google Cloud
- If Google Cloud fails → tries Whisper

This ensures the system always works if at least one engine is available.

## Recommendations

**For Python 3.14 users:**
- Use `STT_ENGINE=google` (Whisper won't work yet)

**For Python 3.10-3.13 users:**
- Use `STT_ENGINE=whisper` for offline reliability
- Keep Google as backup option

**For best of both:**
- Set `STT_ENGINE=whisper` as default
- System will auto-fallback to Google if Whisper fails

