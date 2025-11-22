# Document Format Support

The song parser now supports multiple file formats:

## Supported Formats

### ✅ .txt Files
- Fully supported
- Handles multiple encodings (UTF-8, Latin1, CP1252, etc.)
- Standard format with TITLE, ARTIST, sections

### ✅ .docx Files
- Fully supported
- Extracts text from Word documents
- Requires: `pip install python-docx`

### ⚠️ .doc Files
- **Not fully supported** (older Microsoft Word format)
- These files are skipped during parsing
- **Solution:** Convert .doc to .docx or .txt

## File Format Requirements

### For .txt Files:
```
TITLE: Song Name
ARTIST: Artist Name
LANGUAGE: English
DURATION: 3:45

[Verse 1]
Lyrics here

[Chorus]
Chorus lyrics
```

### For .docx Files:
- Any Word document with lyrics
- Parser extracts all text from paragraphs
- Should follow similar structure (TITLE, ARTIST, sections)
- Text is extracted in order

## Converting Files

### Convert .doc to .docx:
1. Open .doc file in Microsoft Word
2. File → Save As
3. Choose format: "Word Document (*.docx)"
4. Save

### Convert .docx to .txt:
1. Open .docx in Word
2. File → Save As
3. Choose format: "Plain Text (*.txt)"
4. Save

### Batch Conversion (PowerShell):
```powershell
# Convert all .docx to .txt (requires Word)
# Or use online converters
```

## Installation

To support .docx files:
```bash
cd backend
venv\Scripts\activate
pip install python-docx
```

## Parser Behavior

- **.txt files**: Parsed with encoding detection
- **.docx files**: Text extracted from all paragraphs
- **.doc files**: Skipped (not supported)
- **Other formats**: Ignored

The parser automatically detects file type and processes accordingly.

