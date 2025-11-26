"""Parse song files and generate metadata."""
import json
import re
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
from config import SONGS_LIBRARY_PATH, METADATA_PATH

# Try to import docx parser
try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    print("Warning: python-docx not installed. .docx files will be skipped.")
    print("Install with: pip install python-docx")


class SongParser:
    """Parse song files and build metadata index."""
    
    def __init__(self):
        self.library_path = Path(SONGS_LIBRARY_PATH)
        self.metadata_path = Path(METADATA_PATH)
    
    def parse_song_file(self, file_path: Path) -> Optional[Dict]:
        """Parse a single song file and extract metadata."""
        try:
            # Handle different file types
            file_ext = file_path.suffix.lower()
            
            if file_ext == '.docx':
                content = self._read_docx(file_path)
            elif file_ext == '.doc':
                # .doc files are older format, try to read as text or skip
                print(f"Warning: .doc files not fully supported. Skipping {file_path.name}")
                return None
            else:
                # .txt files
                content = self._read_text_file(file_path)
            
            if content is None:
                return None
            
            lines = content.split('\n')
            
            # Extract metadata
            metadata = {
                'id': file_path.stem,  # e.g., 'song_001'
                'title': '',
                'artist': '',
                'language': 'English',
                'duration': '',
                'file': str(file_path.relative_to(self.library_path.parent)),
                'sections': {},
                'lyrics': []
            }
            
            current_section = None
            section_start_line = 0
            lyric_lines = []
            line_number = 0
            
            for line in lines:
                line = line.strip()
                line_number += 1
                
                if not line:
                    continue
                
                # Parse metadata fields
                if line.startswith('TITLE:'):
                    metadata['title'] = line.replace('TITLE:', '').strip()
                elif line.startswith('ARTIST:'):
                    metadata['artist'] = line.replace('ARTIST:', '').strip()
                elif line.startswith('LANGUAGE:'):
                    metadata['language'] = line.replace('LANGUAGE:', '').strip()
                elif line.startswith('DURATION:'):
                    metadata['duration'] = line.replace('DURATION:', '').strip()
                elif re.match(r'\[.*\]', line):
                    # Section header (e.g., [Verse 1], [Chorus])
                    if current_section:
                        # Save previous section
                        if lyric_lines:
                            metadata['sections'][current_section] = {
                                'start_line': section_start_line,
                                'end_line': line_number - 2
                            }
                    
                    current_section = line.strip('[]')
                    section_start_line = len(metadata['lyrics']) + 1
                    lyric_lines = []
                else:
                    # Lyrics line
                    metadata['lyrics'].append(line)
                    lyric_lines.append(line)
            
            # If title not found in metadata, try to extract from first line or filename
            if not metadata['title']:
                # Try first non-empty line as title if it looks like a title
                first_lines = [l.strip() for l in lines[:5] if l.strip() and not l.strip().startswith('[')]
                if first_lines:
                    first_line = first_lines[0]
                    # If first line is short and doesn't look like lyrics, use it as title
                    if len(first_line) < 100 and ' - ' in first_line:
                        # Format: "Song Title - Artist"
                        parts = first_line.split(' - ', 1)
                        metadata['title'] = parts[0].strip()
                        if len(parts) > 1:
                            metadata['artist'] = parts[1].strip()
                        # Remove this line from lyrics
                        if metadata['lyrics'] and metadata['lyrics'][0] == first_line:
                            metadata['lyrics'] = metadata['lyrics'][1:]
                    elif len(first_line) < 60 and not any(keyword in first_line.lower() for keyword in ['verse', 'chorus', 'bridge', 'intro']):
                        # Short line that's not a section header - likely a title
                        metadata['title'] = first_line
                        # Remove from lyrics if present
                        if metadata['lyrics'] and metadata['lyrics'][0] == first_line:
                            metadata['lyrics'] = metadata['lyrics'][1:]
            
            # If still no title, extract from filename
            if not metadata['title']:
                filename = file_path.stem
                # Remove "(2)" patterns
                filename = re.sub(r'\s*\(2\)\s*', '', filename)
                # Remove common suffixes
                filename = re.sub(r'\s*-\s*(lyrics|Lyrics|LYRICS)', '', filename, flags=re.IGNORECASE)
                filename = re.sub(r'\s*by\s+.*$', '', filename, flags=re.IGNORECASE)
                filename = filename.strip()
                
                if filename:
                    metadata['title'] = filename
                else:
                    # Still no title - skip this file
                    return None
            
            # Save last section
            if current_section and lyric_lines:
                metadata['sections'][current_section] = {
                    'start_line': section_start_line,
                    'end_line': len(metadata['lyrics'])
                }
            
            return metadata
            
        except Exception as e:
            print(f"Error parsing {file_path}: {e}")
            return None
    
    def _read_text_file(self, file_path: Path) -> Optional[str]:
        """Read text file with encoding detection."""
        encodings = ['utf-8', 'utf-8-sig', 'latin1', 'cp1252', 'iso-8859-1']
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    return f.read()
            except (UnicodeDecodeError, UnicodeError):
                continue
        print(f"Warning: Could not decode {file_path} with any encoding")
        return None
    
    def _read_docx(self, file_path: Path) -> Optional[str]:
        """Read .docx file and extract text."""
        if not DOCX_AVAILABLE:
            print(f"Warning: Cannot read {file_path.name} - python-docx not installed")
            return None
        
        try:
            doc = Document(file_path)
            paragraphs = []
            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    paragraphs.append(text)
            
            # Also extract text from tables if present
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text = cell.text.strip()
                        if text:
                            paragraphs.append(text)
            
            if paragraphs:
                return '\n'.join(paragraphs)
            else:
                print(f"Warning: {file_path.name} appears to be empty or corrupted")
                return None
        except Exception as e:
            # Some .docx files might actually be .doc files with wrong extension
            if "not a zip file" in str(e).lower():
                print(f"Warning: {file_path.name} may be a .doc file (old format) or corrupted. Skipping.")
            else:
                print(f"Error reading {file_path.name}: {e}")
            return None
    
    def get_all_song_files(self) -> List[Path]:
        """Get all song files from library (.txt, .docx), skipping duplicates."""
        txt_files = list(self.library_path.glob('*.txt'))
        docx_files = list(self.library_path.glob('*.docx')) if DOCX_AVAILABLE else []
        # Skip .doc files for now (older format, harder to parse)
        all_files = sorted(txt_files + docx_files)
        
        # Filter out duplicate files (files with "(2)" or similar in name)
        # Prefer files without "(2)" suffix
        filtered_files = []
        seen_names = set()
        
        for file_path in all_files:
            # Skip files with "(2)" or similar patterns
            if re.search(r'\s*\(2\)\s*', file_path.stem):
                continue
            
            # Get base name (without extension)
            base_name = file_path.stem.lower()
            
            # Skip if we've seen this base name before (case-insensitive)
            if base_name not in seen_names:
                filtered_files.append(file_path)
                seen_names.add(base_name)
        
        return filtered_files
    
    def build_metadata(self) -> Dict:
        """Build metadata index from all song files."""
        song_files = self.get_all_song_files()
        songs = []
        
        for song_file in sorted(song_files):
            metadata = self.parse_song_file(song_file)
            if metadata:
                songs.append(metadata)
        
        metadata_dict = {
            'songs': songs,
            'last_updated': datetime.now().isoformat(),
            'total_songs': len(songs)
        }
        
        return metadata_dict
    
    def save_metadata(self, metadata: Optional[Dict] = None):
        """Save metadata to JSON file."""
        if metadata is None:
            metadata = self.build_metadata()
        
        with open(self.metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        print(f"Saved metadata for {metadata['total_songs']} songs")
    
    def load_metadata(self) -> Dict:
        """Load metadata from JSON file."""
        if not self.metadata_path.exists():
            return {'songs': [], 'last_updated': None, 'total_songs': 0}
        
        with open(self.metadata_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def update_metadata(self):
        """Rebuild and save metadata."""
        self.save_metadata()


if __name__ == '__main__':
    parser = SongParser()
    parser.update_metadata()

