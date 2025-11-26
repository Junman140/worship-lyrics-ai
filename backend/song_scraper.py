"""Web scraper for gospel songs from various sources."""
import requests
import re
import time
import urllib.parse
from pathlib import Path
from typing import Optional, Dict, List
from bs4 import BeautifulSoup
from datetime import datetime
from config import SONGS_LIBRARY_PATH, GENIUS_API_KEY
from song_parser import SongParser

# Note: lyricsgenius requires a token (even free tier), so we use direct scraping instead

# Rate limiting
REQUEST_DELAY = 2  # Seconds between requests to respect servers
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'


class GospelSongScraper:
    """Scrape gospel songs from various online sources."""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': USER_AGENT})
        self.library_path = Path(SONGS_LIBRARY_PATH)
        self.parser = SongParser()
        self.genius_api_key = GENIUS_API_KEY
        
        # Note: We use free web scraping methods (no paid APIs required)
        
        # Known Nigerian gospel artists
        self.nigerian_artists = [
            'Nathaniel Bassey', 'Sinach', 'Ada Ehi', 'Frank Edwards', 'Chioma Jesus',
            'Mercy Chinwo', 'Victoria Orenze', 'Judikay', 'Moses Bliss', 'Nosa',
            'Limoblaze', 'Eben', 'Sammie Okposo', 'Chioma Jesus', 'Mike Aremu',
            'Tope Alabi', 'Gozie Okeke', 'Joe Praise', 'Chineke', 'Tim Godfrey'
        ]
        
        # Top American gospel artists
        self.american_artists = [
            'Kirk Franklin', 'Tasha Cobbs', 'Travis Greene', 'Tamela Mann',
            'Marvin Sapp', 'Fred Hammond', 'Donnie McClurkin', 'CeCe Winans',
            'Israel Houghton', 'Hezekiah Walker', 'William McDowell',
            'Jonathan McReynolds', 'Anthony Brown', 'Tye Tribbett', 'Maverick City Music'
        ]
    
    def search_genius_api(self, query: str) -> Optional[Dict]:
        """Search for song using Genius API if available."""
        if not self.genius_api_key:
            return None
        
        try:
            headers = {'Authorization': f'Bearer {self.genius_api_key}'}
            search_url = "https://api.genius.com/search"
            params = {'q': query}
            
            response = self.session.get(search_url, headers=headers, params=params, timeout=10)
            
            if response.status_code == 401:
                print(f"      Error: Genius API authentication failed (check API key)")
                return None
            elif response.status_code != 200:
                print(f"      Error: Genius API returned status {response.status_code}")
                return None
            
            response.raise_for_status()
            data = response.json()
            hits = data.get('response', {}).get('hits', [])
            
            if not hits:
                return None
            
            hit = hits[0]
            song_info = hit.get('result', {})
            song_url = song_info.get('url', '')
            
            if not song_url:
                print(f"      Error: No URL found for song")
                return None
            
            # Fetch lyrics
            lyrics = self._fetch_genius_lyrics(song_url)
            
            if not lyrics:
                print(f"      Error: Could not extract lyrics from page")
                return None
            
            return {
                'title': song_info.get('title', ''),
                'artist': song_info.get('primary_artist', {}).get('name', ''),
                'lyrics': lyrics,
                'source': 'genius'
            }
        except requests.exceptions.RequestException as e:
            print(f"      Error: Network error - {type(e).__name__}: {str(e)}")
            return None
        except Exception as e:
            print(f"      Error: {type(e).__name__}: {str(e)}")
            return None
    
    def _fetch_genius_lyrics(self, url: str) -> Optional[str]:
        """Fetch lyrics from Genius URL by scraping."""
        if not url:
            return None
        
        try:
            time.sleep(REQUEST_DELAY)
            response = self.session.get(url, timeout=10)
            
            if response.status_code != 200:
                print(f"        Error: Genius page returned status {response.status_code}")
                return None
            
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Check for bot protection
            page_text = soup.get_text().lower()
            if 'captcha' in page_text or 'blocked' in page_text:
                print(f"        Error: Genius blocked request (may need to visit site manually first)")
                return None
            
            # Genius stores lyrics in a div with data-lyrics-container attribute
            lyrics_div = soup.find('div', {'data-lyrics-container': 'true'})
            if not lyrics_div:
                # Alternative: look for lyrics in various possible containers
                lyrics_div = soup.find('div', class_=re.compile('lyrics', re.I))
                if not lyrics_div:
                    # Try finding by aria-label
                    lyrics_div = soup.find('div', {'aria-label': re.compile('lyrics', re.I)})
            
            if lyrics_div:
                # Extract text and clean it
                lyrics = lyrics_div.get_text(separator='\n', strip=True)
                cleaned = self._clean_lyrics(lyrics)
                
                if len(cleaned) > 50:
                    return cleaned
                else:
                    print(f"        Error: Lyrics too short (may be incomplete)")
                    return None
            
            print(f"        Error: Could not find lyrics container on page")
            return None
        except requests.exceptions.RequestException as e:
            print(f"        Error: Network error - {type(e).__name__}: {str(e)}")
            return None
        except Exception as e:
            print(f"        Error: {type(e).__name__}: {str(e)}")
            return None
    
    def search_azlyrics(self, title: str, artist: str) -> Optional[Dict]:
        """Search AZLyrics for song lyrics."""
        try:
            # AZLyrics URL format: https://www.azlyrics.com/lyrics/artist/title.html
            # Clean up the title and artist for URL
            artist_clean = re.sub(r'[^a-z0-9]', '', artist.lower())
            title_clean = re.sub(r'[^a-z0-9]', '', title.lower())
            
            url = f"https://www.azlyrics.com/lyrics/{artist_clean}/{title_clean}.html"
            
            time.sleep(REQUEST_DELAY)
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 404:
                return None  # Song doesn't exist on AZLyrics
            elif response.status_code != 200:
                print(f"      Error: AZLyrics returned status {response.status_code}")
                return None
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Check for bot protection or blocked content
            page_text = soup.get_text().lower()
            if 'blocked' in page_text or 'captcha' in page_text or 'access denied' in page_text:
                print(f"      Error: AZLyrics blocked request (may need to visit site manually first)")
                return None
            
            # AZLyrics stores lyrics in a div after comments
            lyrics_div = None
            for div in soup.find_all('div'):
                if div.get('class') and 'col-xs-12' in div.get('class'):
                    if 'Usage of azlyrics.com content' in div.get_text():
                        # Next div after this should be lyrics
                        lyrics_div = div.find_next_sibling('div')
                        break
            
            if not lyrics_div:
                # Try alternative method
                lyrics_div = soup.find('div', class_=re.compile('col-xs-12 col-lg-8', re.I))
                if lyrics_div:
                    # Find the div that doesn't contain the disclaimer
                    for div in lyrics_div.find_all('div'):
                        text = div.get_text().strip()
                        if len(text) > 100 and 'Usage of azlyrics.com' not in text:
                            lyrics_div = div
                            break
            
            if lyrics_div:
                lyrics = lyrics_div.get_text(separator='\n', strip=True)
                cleaned = self._clean_lyrics(lyrics)
                
                if len(cleaned) > 50:  # Reasonable length check
                    return {
                        'title': title,
                        'artist': artist,
                        'lyrics': cleaned,
                        'source': 'azlyrics'
                    }
                else:
                    print(f"      Error: Lyrics too short (may be incomplete)")
            
            return None
        except requests.exceptions.RequestException as e:
            print(f"      Error: Network error - {type(e).__name__}: {str(e)}")
            return None
        except Exception as e:
            print(f"      Error: {type(e).__name__}: {str(e)}")
            return None
    
    def search_genius_direct(self, title: str, artist: str) -> Optional[Dict]:
        """Search Genius directly via web scraping (free, no API key needed)."""
        try:
            # Try Genius public search API (no auth required for search)
            search_query = f"{artist} {title}"
            search_url = f"https://genius.com/api/search/multi?per_page=5&q={urllib.parse.quote(search_query)}"
            
            response = self.session.get(search_url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                # Find song in results
                sections = data.get('response', {}).get('sections', [])
                song_url = None
                song_title = None
                song_artist = None
                
                for section in sections:
                    hits = section.get('hits', [])
                    for hit in hits:
                        result = hit.get('result', {})
                        result_type = result.get('type', '')
                        if result_type == 'song':
                            song_url = result.get('url', '')
                            song_title = result.get('title', '')
                            primary_artist = result.get('primary_artist', {})
                            song_artist = primary_artist.get('name', '')
                            break
                    if song_url:
                        break
                
                if song_url:
                    # Fetch lyrics from the song page
                    lyrics = self._fetch_genius_lyrics(song_url)
                    
                    if lyrics and len(lyrics) > 50:
                        return {
                            'title': song_title or title,
                            'artist': song_artist or artist,
                            'lyrics': lyrics,
                            'source': 'genius-free'
                        }
            
            return None
        except requests.exceptions.RequestException:
            return None
        except Exception:
            return None
    
    def search_lyricsovh(self, title: str, artist: str, retries: int = 2) -> Optional[Dict]:
        """Search Lyrics.ovh API (free, no API key needed) with retry logic."""
        for attempt in range(retries + 1):
            try:
                # Lyrics.ovh API format: https://api.lyrics.ovh/v1/artist/title
                # URL encode artist and title
                artist_encoded = urllib.parse.quote(artist)
                title_encoded = urllib.parse.quote(title)
                
                url = f"https://api.lyrics.ovh/v1/{artist_encoded}/{title_encoded}"
                
                # Use longer timeout and retry on timeout
                timeout = 20 if attempt == 0 else 30
                response = self.session.get(url, timeout=timeout)
                
                if response.status_code == 404:
                    return None  # Song doesn't exist
                elif response.status_code != 200:
                    if attempt < retries:
                        time.sleep(1)  # Wait before retry
                        continue
                    print(f"      Error: Lyrics.ovh returned status {response.status_code}")
                    return None
                
                data = response.json()
                
                # Check for error in response
                if 'error' in data:
                    return None
                
                lyrics = data.get('lyrics', '').strip()
                
                if lyrics and len(lyrics) > 50:
                    cleaned = self._clean_lyrics(lyrics)
                    return {
                        'title': title,
                        'artist': artist,
                        'lyrics': cleaned,
                        'source': 'lyricsovh'
                    }
                
                return None
            except requests.exceptions.Timeout:
                if attempt < retries:
                    print(f"      Timeout, retrying ({attempt + 1}/{retries})...")
                    time.sleep(2)
                    continue
                return None
            except requests.exceptions.RequestException as e:
                if attempt < retries and 'timeout' in str(e).lower():
                    time.sleep(2)
                    continue
                return None
            except Exception as e:
                return None
        
        return None
    
    def search_lyricscom(self, title: str, artist: str) -> Optional[Dict]:
        """Search Lyrics.com for song lyrics."""
        try:
            # Search on lyrics.com
            search_url = "https://www.lyrics.com/lyrics/" + f"{artist} {title}".replace(' ', '%20')
            
            time.sleep(REQUEST_DELAY)
            response = self.session.get(search_url, timeout=10)
            
            if response.status_code == 404:
                return None  # Song doesn't exist on Lyrics.com
            elif response.status_code != 200:
                print(f"      Error: Lyrics.com returned status {response.status_code}")
                return None
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Check for bot protection
            page_text = soup.get_text().lower()
            if 'blocked' in page_text or 'captcha' in page_text or 'access denied' in page_text:
                print(f"      Error: Lyrics.com blocked request")
                return None
            
            # Find lyrics content
            lyrics_div = soup.find('pre', {'id': 'lyric-body-text'})
            if not lyrics_div:
                lyrics_div = soup.find('div', class_=re.compile('lyric-body', re.I))
            
            if lyrics_div:
                lyrics = lyrics_div.get_text(separator='\n', strip=True)
                cleaned = self._clean_lyrics(lyrics)
                
                if len(cleaned) > 50:
                    return {
                        'title': title,
                        'artist': artist,
                        'lyrics': cleaned,
                        'source': 'lyricscom'
                    }
                else:
                    print(f"      Error: Lyrics too short (may be incomplete)")
            
            return None
        except requests.exceptions.RequestException as e:
            print(f"      Error: Network error - {type(e).__name__}: {str(e)}")
            return None
        except Exception as e:
            print(f"      Error: {type(e).__name__}: {str(e)}")
            return None
    
    def _clean_lyrics(self, lyrics: str) -> str:
        """Clean and format lyrics text."""
        # Remove common website artifacts
        lyrics = re.sub(r'^\s*\[.*?\]\s*$', '', lyrics, flags=re.MULTILINE)  # Remove [Verse] if not in brackets
        lyrics = re.sub(r'^\s*\(.*?\)\s*$', '', lyrics, flags=re.MULTILINE)  # Remove standalone parentheses
        lyrics = re.sub(r'\n{3,}', '\n\n', lyrics)  # Remove excessive newlines
        lyrics = lyrics.strip()
        
        return lyrics
    
    def search_song(self, title: str, artist: str, verbose: bool = True) -> Optional[Dict]:
        """Search for a song across multiple sources."""
        if verbose:
            print(f"    Searching across multiple sources...")
        
        # Try Genius direct scraping (free, no API key needed)
        if verbose:
            print(f"    Trying Genius (free direct scraping)...")
        result = self.search_genius_direct(title, artist)
        if result:
            if verbose:
                print(f"    ✓ Found on Genius (free scraping)")
            return result
        elif verbose:
            print(f"    ✗ Genius: Not found")
        
        # Try Lyrics.ovh API (free, no key needed) - with retry logic
        if verbose:
            print(f"    Trying Lyrics.ovh API...")
        result = self.search_lyricsovh(title, artist, retries=2)
        if result:
            if verbose:
                print(f"    ✓ Found on Lyrics.ovh")
            return result
        elif verbose:
            print(f"    ✗ Lyrics.ovh: Not found or timeout")
        
        # Try AZLyrics
        if verbose:
            print(f"    Trying AZLyrics...")
        result = self.search_azlyrics(title, artist)
        if result:
            if verbose:
                print(f"    ✓ Found on AZLyrics")
            return result
        elif verbose:
            print(f"    ✗ AZLyrics: Not found or error")
        
        # Try Lyrics.com (last resort - often blocked)
        if verbose:
            print(f"    Trying Lyrics.com...")
        result = self.search_lyricscom(title, artist)
        if result:
            if verbose:
                print(f"    ✓ Found on Lyrics.com")
            return result
        elif verbose:
            print(f"    ✗ Lyrics.com: Not found or error")
        
        if verbose:
            print(f"    ✗ All sources failed")
        return None
    
    def format_song_file(self, song_data: Dict) -> str:
        """Format song data into the standard file format."""
        title = song_data.get('title', 'Unknown Title')
        artist = song_data.get('artist', 'Unknown Artist')
        lyrics = song_data.get('lyrics', '')
        
        # Detect sections in lyrics
        lines = lyrics.split('\n')
        formatted = [
            f"TITLE: {title}",
            f"ARTIST: {artist}",
            "LANGUAGE: English",
            "DURATION: 0:00",
            ""
        ]
        
        current_section = None
        for line in lines:
            line = line.strip()
            
            if not line:
                formatted.append('')
                continue
            
            # Detect section headers (common patterns)
            section_patterns = [
                r'^(verse\s*\d*|chorus|bridge|intro|outro|pre.?chorus|hook|interlude)$',
                r'^\[(verse\s*\d*|chorus|bridge|intro|outro|pre.?chorus|hook|interlude)\]',
                r'^(verse\s*\d*|chorus|bridge|intro|outro|pre.?chorus|hook|interlude):'
            ]
            
            is_section = False
            section_name = None
            
            for pattern in section_patterns:
                match = re.match(pattern, line, re.IGNORECASE)
                if match:
                    is_section = True
                    section_name = match.group(1) if match.groups() else line
                    # Clean section name
                    section_name = re.sub(r'^\[|\]$', '', section_name).strip()
                    # Capitalize properly
                    if section_name.lower().startswith('verse'):
                        num = re.search(r'\d+', section_name)
                        if num:
                            section_name = f"Verse {num.group()}"
                        else:
                            section_name = "Verse 1"
                    else:
                        section_name = section_name.capitalize()
                    break
            
            if is_section:
                formatted.append(f"[{section_name}]")
                current_section = section_name
            else:
                formatted.append(line)
        
        return '\n'.join(formatted)
    
    def save_song(self, song_data: Dict) -> Optional[str]:
        """Save song to library with proper filename."""
        title = song_data.get('title', 'Unknown')
        artist = song_data.get('artist', 'Unknown')
        
        # Create safe filename
        safe_title = re.sub(r'[<>:"/\\|?*]', '', title)
        safe_artist = re.sub(r'[<>:"/\\|?*]', '', artist)
        filename = f"{safe_title} - {safe_artist}.txt"
        
        # Check if file already exists
        file_path = self.library_path / filename
        if file_path.exists():
            print(f"  ⚠️  Song already exists: {filename}")
            return None
        
        # Format and save
        formatted_content = self.format_song_file(song_data)
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(formatted_content)
            
            print(f"  ✅ Saved: {filename}")
            return str(file_path)
        except Exception as e:
            print(f"  ❌ Error saving {filename}: {e}")
            return None
    
    def scrape_nigerian_gospel_songs(self, limit: int = 10) -> List[str]:
        """Scrape popular Nigerian gospel songs."""
        print(f"\n🎵 Scraping Nigerian Gospel Songs (limit: {limit})...")
        print("=" * 60)
        
        saved_files = []
        count = 0
        
        # Common Nigerian gospel songs to search for
        songs_to_search = [
            ("Way Maker", "Sinach"),
            ("Great Jehovah", "Nathaniel Bassey"),
            ("Imela", "Nathaniel Bassey"),
            ("Yes & Amen", "Nathaniel Bassey"),
            ("Onise Iyanu", "Nathaniel Bassey"),
            ("Only You Jesus", "Nathaniel Bassey"),
            ("Jesus", "Ada Ehi"),
            ("Only You", "Ada Ehi"),
            ("Cheta", "Mercy Chinwo"),
            ("Excess Love", "Mercy Chinwo"),
        ]
        
        for title, artist in songs_to_search[:limit]:
            if count >= limit:
                break
            
            print(f"\n🔍 Searching: '{title}' by {artist}...")
            
            song_data = self.search_song(title, artist, verbose=True)
            
            if song_data:
                file_path = self.save_song(song_data)
                if file_path:
                    saved_files.append(file_path)
                    count += 1
            else:
                print(f"  ❌ Not found on any source")
            
            time.sleep(REQUEST_DELAY)
        
        return saved_files
    
    def scrape_american_gospel_songs(self, limit: int = 10) -> List[str]:
        """Scrape top American gospel songs."""
        print(f"\n🎵 Scraping Top American Gospel Songs (limit: {limit})...")
        print("=" * 60)
        
        saved_files = []
        count = 0
        
        # Popular American gospel songs
        songs_to_search = [
            ("Amazing Grace", "Kirk Franklin"),
            ("Break Every Chain", "Tasha Cobbs"),
            ("You Deserve It", "J.J. Hairston & Youthful Praise"),
            ("Intentional", "Travis Greene"),
            ("Good Good Father", "Chris Tomlin"),
            ("What a Beautiful Name", "Hillsong Worship"),
            ("Great Is Thy Faithfulness", "Thomas Chisholm"),
            ("How Great Is Our God", "Chris Tomlin"),
            ("Oceans", "Hillsong United"),
            ("10,000 Reasons", "Matt Redman"),
        ]
        
        for title, artist in songs_to_search[:limit]:
            if count >= limit:
                break
            
            print(f"\n🔍 Searching: '{title}' by {artist}...")
            
            song_data = self.search_song(title, artist, verbose=True)
            
            if song_data:
                file_path = self.save_song(song_data)
                if file_path:
                    saved_files.append(file_path)
                    count += 1
            else:
                print(f"  ❌ Not found on any source")
            
            time.sleep(REQUEST_DELAY)
        
        return saved_files
    
    def scrape_custom_search(self, query: str, artist: str = None) -> Optional[str]:
        """Scrape a specific song by search query."""
        print(f"\n🔍 Searching for: '{query}'...")
        
        # Try to parse query for artist and title
        if not artist and " - " in query:
            parts = query.split(" - ", 1)
            artist = parts[0].strip()
            title = parts[1].strip()
        elif not artist and " by " in query.lower():
            parts = re.split(r'\s+by\s+', query, flags=re.IGNORECASE)
            title = parts[0].strip()
            artist = parts[1].strip() if len(parts) > 1 else None
        else:
            title = query
            artist = artist or ""
        
        # Try Genius API first if available
        if self.genius_api_key:
            result = self.search_genius_api(f"{artist} {title}" if artist else title)
            if result:
                file_path = self.save_song(result)
                return file_path
        
        # Try with parsed artist/title
        song_data = self.search_song(title, artist) if artist else None
        
        if not song_data:
            # Try searching with full query
            if self.genius_api_key:
                song_data = self.search_genius_api(query)
        
        if song_data:
            file_path = self.save_song(song_data)
            return file_path
        else:
            print("  ❌ Song not found")
            return None
    
    def update_metadata(self):
        """Update song metadata after scraping."""
        print("\n📝 Updating metadata...")
        self.parser.update_metadata()
        print("✅ Metadata updated!")


def main():
    """Main function to run the scraper."""
    import sys
    
    scraper = GospelSongScraper()
    
    # Check for command-line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "nigerian":
            limit = int(sys.argv[2]) if len(sys.argv) > 2 else 10
            saved_files = scraper.scrape_nigerian_gospel_songs(limit)
            if saved_files:
                scraper.update_metadata()
            return
        
        elif command == "american":
            limit = int(sys.argv[2]) if len(sys.argv) > 2 else 10
            saved_files = scraper.scrape_american_gospel_songs(limit)
            if saved_files:
                scraper.update_metadata()
            return
        
        elif command == "search":
            query = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else None
            if query:
                result = scraper.scrape_custom_search(query)
                if result:
                    scraper.update_metadata()
            else:
                print("Usage: python song_scraper.py search 'Song Title - Artist'")
            return
        
        elif command == "help":
            print("""
Gospel Song Scraper - Command Line Usage

Usage:
  python song_scraper.py [command] [options]

Commands:
  nigerian [limit]    Scrape Nigerian gospel songs (default: 10)
  american [limit]    Scrape American gospel songs (default: 10)
  search <query>      Search for a specific song
  help               Show this help message


            """)
            return
    
    # Interactive mode
    print("\n" + "=" * 60)
    print("🎼 GOSPEL SONG SCRAPER")
    print("=" * 60)
    print("\nThis script will scrape gospel songs from the web")
    print("and add them to your songs library.")
    print("\n⚠️  Please respect website terms of service and rate limits.")
    print("\nOptions:")
    print("1. Scrape Nigerian Gospel Songs")
    print("2. Scrape Top American Gospel Songs")
    print("3. Scrape Both")
    print("4. Search for a specific song")
    
    choice = input("\nEnter your choice (1-4): ").strip()
    
    saved_files = []
    
    if choice == "1":
        limit = input("How many songs? (default 10): ").strip()
        limit = int(limit) if limit.isdigit() else 10
        saved_files = scraper.scrape_nigerian_gospel_songs(limit)
    
    elif choice == "2":
        limit = input("How many songs? (default 10): ").strip()
        limit = int(limit) if limit.isdigit() else 10
        saved_files = scraper.scrape_american_gospel_songs(limit)
    
    elif choice == "3":
        nigerian_limit = input("How many Nigerian songs? (default 10): ").strip()
        nigerian_limit = int(nigerian_limit) if nigerian_limit.isdigit() else 10
        
        american_limit = input("How many American songs? (default 10): ").strip()
        american_limit = int(american_limit) if american_limit.isdigit() else 10
        
        saved_files.extend(scraper.scrape_nigerian_gospel_songs(nigerian_limit))
        saved_files.extend(scraper.scrape_american_gospel_songs(american_limit))
    
    elif choice == "4":
        query = input("Enter song title (and optionally artist): ").strip()
        result = scraper.scrape_custom_search(query)
        if result:
            saved_files.append(result)
    
    else:
        print("Invalid choice!")
        return
    
    if saved_files:
        print(f"\n✅ Successfully scraped {len(saved_files)} songs!")
        scraper.update_metadata()
    else:
        print("\n⚠️  No songs were scraped.")


if __name__ == '__main__':
    main()

