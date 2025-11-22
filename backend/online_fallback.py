"""Online lyrics fallback using Genius API."""
import requests
import re
import json
from pathlib import Path
from typing import Optional, Dict, List
from config import GENIUS_API_KEY, ENABLE_ONLINE_FALLBACK, SONGS_LIBRARY_PATH
from song_parser import SongParser


class OnlineFallback:
    """Search online lyrics databases when offline matching fails."""
    
    def __init__(self):
        """Initialize online fallback with API key."""
        self.api_key = GENIUS_API_KEY
        self.enabled = ENABLE_ONLINE_FALLBACK and bool(self.api_key)
        self.base_url = "https://api.genius.com"
        self.parser = SongParser()
    
    def search_song(self, query: str) -> Optional[Dict]:
        """Search for a song using Genius API."""
        if not self.enabled:
            return None
        
        try:
            headers = {
                'Authorization': f'Bearer {self.api_key}'
            }
            
            # Search for songs
            search_url = f"{self.base_url}/search"
            params = {'q': query}
            
            response = requests.get(search_url, headers=headers, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            hits = data.get('response', {}).get('hits', [])
            
            if not hits:
                return None
            
            # Get the first (most relevant) result
            hit = hits[0]
            song_info = hit.get('result', {})
            
            song_id = song_info.get('id')
            title = song_info.get('title', '')
            artist = song_info.get('primary_artist', {}).get('name', '')
            url = song_info.get('url', '')
            
            # Fetch lyrics
            lyrics = self._fetch_lyrics_from_url(url)
            
            if not lyrics:
                return None
            
            return {
                'title': title,
                'artist': artist,
                'lyrics': lyrics,
                'source': 'genius',
                'url': url
            }
            
        except Exception as e:
            print(f"Error searching online: {e}")
            return None
    
    def _fetch_lyrics_from_url(self, url: str) -> Optional[str]:
        """Fetch lyrics from Genius song page."""
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            html = response.text
            
            # Extract lyrics from HTML (Genius embeds lyrics in a specific div)
            # This is a simplified extraction - may need adjustment based on actual HTML structure
            pattern = r'<div[^>]*class="[^"]*lyrics[^"]*"[^>]*>.*?</div>'
            match = re.search(pattern, html, re.DOTALL | re.IGNORECASE)
            
            if match:
                lyrics_html = match.group(0)
                # Remove HTML tags
                lyrics = re.sub(r'<[^>]+>', '\n', lyrics_html)
                # Clean up whitespace
                lyrics = re.sub(r'\n\s*\n', '\n\n', lyrics)
                return lyrics.strip()
            
            # Alternative: Try to extract from data attributes or JSON-LD
            # This is a fallback method
            json_pattern = r'<script[^>]*>.*?"lyrics":"(.*?)".*?</script>'
            json_match = re.search(json_pattern, html, re.DOTALL)
            
            if json_match:
                lyrics_json = json_match.group(1)
                lyrics = lyrics_json.replace('\\n', '\n').replace('\\"', '"')
                return lyrics.strip()
            
            return None
            
        except Exception as e:
            print(f"Error fetching lyrics from URL: {e}")
            return None
    
    def cache_song(self, song_data: Dict) -> Optional[str]:
        """Cache a song from online search to local library."""
        try:
            library_path = Path(SONGS_LIBRARY_PATH)
            library_path.mkdir(exist_ok=True)
            
            # Generate song ID
            existing_songs = list(library_path.glob('song_*.txt'))
            if existing_songs:
                max_num = max([int(f.stem.split('_')[1]) for f in existing_songs if f.stem.split('_')[1].isdigit()])
                new_id = f"song_{max_num + 1:03d}"
            else:
                new_id = "song_001"
            
            # Create song file
            song_file = library_path / f"{new_id}.txt"
            
            # Format lyrics with sections
            lyrics_text = self._format_lyrics_for_file(song_data)
            
            # Write song file
            with open(song_file, 'w', encoding='utf-8') as f:
                f.write(f"TITLE: {song_data['title']}\n")
                f.write(f"ARTIST: {song_data['artist']}\n")
                f.write("LANGUAGE: English\n")
                f.write("DURATION: \n")
                f.write("\n")
                f.write(lyrics_text)
            
            # Update metadata
            self.parser.update_metadata()
            
            print(f"Cached song: {song_data['title']} -> {song_file.name}")
            return new_id
            
        except Exception as e:
            print(f"Error caching song: {e}")
            return None
    
    def _format_lyrics_for_file(self, song_data: Dict) -> str:
        """Format lyrics text with section markers."""
        lyrics = song_data.get('lyrics', '')
        
        # Try to detect sections (Verse, Chorus, Bridge, etc.)
        # This is a simple heuristic - can be improved
        lines = lyrics.split('\n')
        formatted = []
        current_section = None
        
        for line in lines:
            line = line.strip()
            if not line:
                formatted.append('')
                continue
            
            # Check if line looks like a section header
            section_keywords = ['verse', 'chorus', 'bridge', 'intro', 'outro', 'pre-chorus']
            line_lower = line.lower()
            
            is_section_header = False
            for keyword in section_keywords:
                if keyword in line_lower and len(line) < 50:  # Likely a header if short
                    is_section_header = True
                    current_section = line
                    formatted.append(f"[{line}]")
                    break
            
            if not is_section_header:
                formatted.append(line)
        
        return '\n'.join(formatted)
    
    def search_and_cache(self, query: str) -> Optional[Dict]:
        """Search online and cache result if found."""
        song_data = self.search_song(query)
        
        if song_data:
            song_id = self.cache_song(song_data)
            if song_id:
                return {
                    'song_id': song_id,
                    'title': song_data['title'],
                    'artist': song_data['artist'],
                    'source': 'online',
                    'cached': True
                }
        
        return None


if __name__ == '__main__':
    # Test online fallback
    fallback = OnlineFallback()
    
    if not fallback.enabled:
        print("Online fallback not enabled. Set GENIUS_API_KEY in .env file.")
    else:
        query = "Amazing Grace"
        print(f"Searching for: '{query}'")
        
        result = fallback.search_and_cache(query)
        if result:
            print(f"\nFound and cached: {result['title']} by {result['artist']}")
            print(f"Song ID: {result['song_id']}")
        else:
            print("Song not found online")

