import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import apiService from '../services/api';
import './ControlPanel.css';

function ControlPanel() {
  const [isListening, setIsListening] = useState(false);
  const [currentSong, setCurrentSong] = useState(null);
  const [transcription, setTranscription] = useState('');
  const [songs, setSongs] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [status, setStatus] = useState('Ready');

  // Poll for current song updates
  useEffect(() => {
    const interval = setInterval(() => {
      if (isListening) {
        apiService.getCurrentSong()
          .then(response => {
            const data = response.data;
            if (data.status === 'found' && data.song) {
              setCurrentSong(data.song);
              setTranscription(data.transcription || '');
              setStatus(`Listening - ${data.song.confidence?.toFixed(0) || 0}% confidence`);
            } else if (data.transcription) {
              setTranscription(data.transcription);
              setStatus('Listening - No match found');
            }
          })
          .catch(error => {
            console.error('Error fetching current song:', error);
            setStatus('Error connecting to server');
          });
      }
    }, 1000); // Poll every second

    return () => clearInterval(interval);
  }, [isListening]);

  // Load songs on mount
  useEffect(() => {
    apiService.getSongs()
      .then(response => {
        setSongs(response.data.songs || []);
      })
      .catch(error => {
        console.error('Error loading songs:', error);
      });
  }, []);

  const handleStartListening = () => {
    apiService.startListening()
      .then(response => {
        setIsListening(true);
        setStatus('Listening started...');
        setCurrentSong(null);
        setTranscription('');
      })
      .catch(error => {
        console.error('Error starting listening:', error);
        setStatus('Error: Could not start listening');
      });
  };

  const handleStopListening = () => {
    apiService.stopListening()
      .then(response => {
        setIsListening(false);
        setStatus('Stopped');
      })
      .catch(error => {
        console.error('Error stopping listening:', error);
        setStatus('Error: Could not stop listening');
      });
  };

  const handleSearch = (e) => {
    const query = e.target.value;
    setSearchQuery(query);

    if (query.length > 0) {
      apiService.searchSongs(query)
        .then(response => {
          setSearchResults(response.data.results || []);
        })
        .catch(error => {
          console.error('Error searching songs:', error);
        });
    } else {
      setSearchResults([]);
    }
  };

  const handleSelectSong = (songId) => {
    apiService.selectSong(songId)
      .then(response => {
        setCurrentSong(response.data.song);
        setStatus('Song manually selected');
        setSearchQuery('');
        setSearchResults([]);
      })
      .catch(error => {
        console.error('Error selecting song:', error);
        setStatus('Error selecting song');
      });
  };

  const handleReloadMetadata = () => {
    apiService.reloadMetadata()
      .then(response => {
        setStatus('Metadata reloaded');
        // Reload songs list
        return apiService.getSongs();
      })
      .then(response => {
        setSongs(response.data.songs || []);
      })
      .catch(error => {
        console.error('Error reloading metadata:', error);
        setStatus('Error reloading metadata');
      });
  };

  return (
    <div className="control-panel">
      <header className="control-header">
        <h1>TPH Worship Lyrics AI - Control Panel</h1>
        <div className="header-links">
          <Link to="/preview" target="_blank" className="header-link preview-link">
            Preview Output
          </Link>
          <Link to="/presentation" target="_blank" className="header-link presentation-link">
            Presentation Mode
          </Link>
          <Link to="/monitoring" target="_blank" className="header-link monitoring-link">
            AI Monitoring
          </Link>
        </div>
      </header>

      <div className="control-content">
        <div className="control-section">
          <h2>Audio Control</h2>
          <div className="button-group">
            {!isListening ? (
              <button className="btn btn-primary" onClick={handleStartListening}>
                Start Listening
              </button>
            ) : (
              <button className="btn btn-danger" onClick={handleStopListening}>
                Stop Listening
              </button>
            )}
            <button className="btn btn-secondary" onClick={handleReloadMetadata}>
              Reload Metadata
            </button>
          </div>
          <div className="status-display">
            <span className="status-label">Status:</span>
            <span className={`status-value ${isListening ? 'listening' : ''}`}>
              {status}
            </span>
          </div>
        </div>

        <div className="control-section">
          <h2>Current Song</h2>
          {currentSong ? (
            <div className="current-song">
              <div className="song-title">{currentSong.title}</div>
              <div className="song-artist">{currentSong.artist}</div>
              <div className="song-section">Section: {currentSong.section || 'N/A'}</div>
              <div className="song-confidence">
                Confidence: {currentSong.confidence?.toFixed(0) || 0}%
                <div className="confidence-bar">
                  <div
                    className="confidence-fill"
                    style={{ width: `${currentSong.confidence || 0}%` }}
                  />
                </div>
              </div>
              {currentSong.matched_line && (
                <div className="matched-line">
                  Matched: "{currentSong.matched_line}"
                </div>
              )}
              {currentSong.next_section && (
                <div className="next-section">
                  Next: {currentSong.next_section}
                </div>
              )}
            </div>
          ) : (
            <div className="no-song">No song detected yet</div>
          )}
        </div>

        <div className="control-section">
          <h2>Transcription</h2>
          <div className="transcription-box">
            {transcription || 'No transcription yet...'}
          </div>
        </div>

        <div className="control-section">
          <h2>Manual Song Selection</h2>
          <input
            type="text"
            className="search-input"
            placeholder="Search songs by title or artist..."
            value={searchQuery}
            onChange={handleSearch}
          />
          {searchResults.length > 0 && (
            <div className="search-results">
              {searchResults.map((song) => (
                <div
                  key={song.id}
                  className="search-result-item"
                  onClick={() => handleSelectSong(song.id)}
                >
                  <div className="result-title">{song.title}</div>
                  <div className="result-artist">{song.artist}</div>
                </div>
              ))}
            </div>
          )}
          {searchQuery && searchResults.length === 0 && (
            <div className="no-results">No songs found</div>
          )}
        </div>

        <div className="control-section">
          <h2>Song Library</h2>
          <div className="song-count">Total songs: {songs.length}</div>
          {songs.length > 0 && (
            <div className="songs-list">
              {songs.slice(0, 10).map((song) => (
                <div key={song.id} className="song-item">
                  <span className="song-item-title">{song.title}</span>
                  <span className="song-item-artist">{song.artist}</span>
                  <button
                    className="btn btn-small"
                    onClick={() => handleSelectSong(song.id)}
                  >
                    Select
                  </button>
                </div>
              ))}
              {songs.length > 10 && (
                <div className="more-songs">
                  ... and {songs.length - 10} more songs
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default ControlPanel;

