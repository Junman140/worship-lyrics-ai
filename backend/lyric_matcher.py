"""Lyric matching engine using fuzzy matching."""
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from rapidfuzz import fuzz, process
from config import METADATA_PATH, CONFIDENCE_THRESHOLD


class LyricMatcher:
    """Match transcribed text to song lyrics using fuzzy matching."""
    
    def __init__(self, threshold: int = None):
        """Initialize lyric matcher with metadata."""
        self.threshold = threshold or CONFIDENCE_THRESHOLD
        self.metadata = self.load_metadata()
        self.song_index = self._build_index()
    
    def load_metadata(self) -> Dict:
        """Load songs metadata."""
        metadata_path = Path(METADATA_PATH)
        if not metadata_path.exists():
            return {'songs': []}
        
        with open(metadata_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _build_index(self) -> List[Dict]:
        """Build searchable index from metadata."""
        index = []
        
        for song in self.metadata.get('songs', []):
            song_id = song['id']
            title = song['title']
            artist = song.get('artist', '')
            
            # Index each line with its context
            for i, line in enumerate(song.get('lyrics', []), 1):
                # Determine section for this line
                section = self._find_section_for_line(song, i)
                
                index.append({
                    'song_id': song_id,
                    'title': title,
                    'artist': artist,
                    'line_number': i,
                    'line_text': line,
                    'section': section,
                    'full_context': f"{title} {artist} {line}".lower()
                })
        
        return index
    
    def _find_section_for_line(self, song: Dict, line_number: int) -> str:
        """Find which section a line belongs to."""
        sections = song.get('sections', {})
        
        for section_name, section_info in sections.items():
            start = section_info.get('start_line', 0)
            end = section_info.get('end_line', 0)
            
            if start <= line_number <= end:
                return section_name
        
        return 'Unknown'
    
    def match_text(self, text: str, max_results: int = 5) -> List[Dict]:
        """Match transcribed text to song lyrics."""
        if not text or not text.strip():
            return []
        
        text = text.strip().lower()
        
        # Use RapidFuzz to find best matches
        # Match against line_text with higher weight
        matches = []
        
        for item in self.song_index:
            # Calculate similarity scores
            line_score = fuzz.ratio(text, item['line_text'].lower())
            partial_score = fuzz.partial_ratio(text, item['line_text'].lower())
            token_score = fuzz.token_sort_ratio(text, item['line_text'].lower())
            
            # Weighted average
            combined_score = (line_score * 0.5 + partial_score * 0.3 + token_score * 0.2)
            
            if combined_score >= self.threshold:
                matches.append({
                    'song_id': item['song_id'],
                    'title': item['title'],
                    'artist': item['artist'],
                    'matched_line': item['line_text'],
                    'line_number': item['line_number'],
                    'section': item['section'],
                    'confidence': round(combined_score, 2),
                    'raw_text': text
                })
        
        # Sort by confidence and remove duplicates (keep best match per song)
        matches.sort(key=lambda x: x['confidence'], reverse=True)
        
        # Group by song and keep best match per song
        seen_songs = {}
        unique_matches = []
        
        for match in matches:
            song_id = match['song_id']
            if song_id not in seen_songs or match['confidence'] > seen_songs[song_id]['confidence']:
                seen_songs[song_id] = match
        
        unique_matches = list(seen_songs.values())
        unique_matches.sort(key=lambda x: x['confidence'], reverse=True)
        
        return unique_matches[:max_results]
    
    def get_best_match(self, text: str) -> Optional[Dict]:
        """Get the best matching song for transcribed text."""
        matches = self.match_text(text, max_results=1)
        return matches[0] if matches else None
    
    def get_song_by_id(self, song_id: str) -> Optional[Dict]:
        """Get full song data by ID."""
        for song in self.metadata.get('songs', []):
            if song['id'] == song_id:
                return song
        return None
    
    def get_song_lyrics(self, song_id: str, section: str = None) -> Optional[Dict]:
        """Get lyrics for a song, optionally filtered by section."""
        song = self.get_song_by_id(song_id)
        if not song:
            return None
        
        lyrics_data = {
            'song_id': song_id,
            'title': song['title'],
            'artist': song.get('artist', ''),
            'sections': song.get('sections', {}),
            'lyrics': song.get('lyrics', [])
        }
        
        if section and section in song.get('sections', {}):
            section_info = song['sections'][section]
            start = section_info.get('start_line', 1) - 1  # Convert to 0-based
            end = section_info.get('end_line', len(song['lyrics']))
            lyrics_data['current_section'] = section
            lyrics_data['section_lyrics'] = song['lyrics'][start:end]
        
        return lyrics_data
    
    def predict_next_section(self, song_id: str, current_section: str) -> Optional[str]:
        """Predict the next section after current one."""
        song = self.get_song_by_id(song_id)
        if not song:
            return None
        
        sections = list(song.get('sections', {}).keys())
        if current_section in sections:
            current_index = sections.index(current_section)
            if current_index < len(sections) - 1:
                return sections[current_index + 1]
            # If last section, might repeat or go to chorus
            if 'Chorus' in sections:
                return 'Chorus'
        
        return None
    
    def reload_metadata(self):
        """Reload metadata (useful after adding new songs)."""
        self.metadata = self.load_metadata()
        self.song_index = self._build_index()
    
    def search_songs(self, query: str) -> List[Dict]:
        """Search songs by title or artist."""
        query = query.lower()
        results = []
        
        for song in self.metadata.get('songs', []):
            title_match = query in song['title'].lower()
            artist_match = query in song.get('artist', '').lower()
            
            if title_match or artist_match:
                results.append({
                    'id': song['id'],
                    'title': song['title'],
                    'artist': song.get('artist', '')
                })
        
        return results


if __name__ == '__main__':
    # Test lyric matcher
    matcher = LyricMatcher()
    
    test_text = "You are Yahweh Alpha and Omega"
    print(f"Searching for: '{test_text}'")
    
    matches = matcher.match_text(test_text)
    print(f"\nFound {len(matches)} matches:")
    for match in matches:
        print(f"  {match['title']} - {match['section']} (confidence: {match['confidence']}%)")
        print(f"    Matched line: {match['matched_line']}")

