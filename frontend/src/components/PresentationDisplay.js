import React, { useState, useEffect } from 'react';
import apiService from '../services/api';
import './PresentationDisplay.css';

function PresentationDisplay() {
  const [presentationData, setPresentationData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    // Poll for presentation data updates
    const interval = setInterval(() => {
      apiService.getPresentationData()
        .then(response => {
          const data = response.data;
          if (data.status === 'found') {
            setPresentationData(data);
            setError(null);
          } else {
            setPresentationData(null);
          }
        })
        .catch(error => {
          console.error('Error fetching presentation data:', error);
          setError('Error connecting to server');
        });
    }, 500); // Poll every 500ms for smoother updates

    return () => clearInterval(interval);
  }, []);

  const handleFullscreen = () => {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen().catch(err => {
        console.error('Error entering fullscreen:', err);
      });
    }
  };

  // Auto-enter fullscreen on mount (optional - can be disabled)
  // useEffect(() => {
  //   handleFullscreen();
  // }, []);

  // Keyboard shortcut for fullscreen (F11)
  useEffect(() => {
    const handleKeyPress = (e) => {
      if (e.key === 'F11') {
        e.preventDefault();
        handleFullscreen();
      }
    };
    window.addEventListener('keydown', handleKeyPress);
    return () => window.removeEventListener('keydown', handleKeyPress);
  }, []);

  if (error) {
    return (
      <div className="presentation-display error">
        <div className="error-message">{error}</div>
      </div>
    );
  }

  if (!presentationData) {
    return (
      <div className="presentation-display">
        <div className="waiting-screen">
          <div className="waiting-title">TPH Worship Lyrics AI</div>
          <div className="waiting-message">Waiting for song detection...</div>
          <div className="waiting-subtitle">Start listening from the Control Panel</div>
          <div className="waiting-instructions">
            <p>Press F11 for fullscreen</p>
            <p>Drag this window to projector/second display</p>
          </div>
        </div>
      </div>
    );
  }

  const { title, artist, section, lyrics, confidence } = presentationData;

  return (
    <div className="presentation-display">
      <div className="presentation-container">
        <div className="presentation-header">
          <div className="presentation-title">{title}</div>
          {artist && (
            <div className="presentation-artist">{artist}</div>
          )}
        </div>

        <div className="presentation-section">
          <div className="section-label">{section || 'Verse'}</div>
        </div>

        <div className="presentation-lyrics">
          {lyrics && lyrics.length > 0 ? (
            lyrics.map((line, index) => (
              <div key={index} className="lyric-line">
                {line}
              </div>
            ))
          ) : (
            <div className="no-lyrics">No lyrics available</div>
          )}
        </div>

        {confidence && confidence > 0 && (
          <div className="presentation-confidence">
            Confidence: {confidence.toFixed(0)}%
          </div>
        )}
      </div>
    </div>
  );
}

export default PresentationDisplay;

