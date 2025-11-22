#!/usr/bin/env python3
"""Utility script to generate metadata from song library."""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from song_parser import SongParser

if __name__ == '__main__':
    parser = SongParser()
    print("Generating metadata from song library...")
    parser.update_metadata()
    print("Metadata generation complete!")

