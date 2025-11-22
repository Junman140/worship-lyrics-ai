import React, { useState, useEffect } from 'react';
import apiService from '../services/api';
import './PreviewOutput.css';

function PreviewOutput() {
  const [presentationData, setPresentationData] = useState(null);
  const [error, setError] = useState(null);
  const [isFullscreen, setIsFullscreen] = useState(false);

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

  // Handle fullscreen changes
  useEffect(() => {
    const handleFullscreenChange = () => {
      setIsFullscreen(!!document.fullscreenElement);
    };

    document.addEventListener('fullscreenchange', handleFullscreenChange);
    return () => document.removeEventListener('fullscreenchange', handleFullscreenChange);
  }, []);

  const handleToggleFullscreen = () => {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen().catch(err => {
        console.error('Error entering fullscreen:', err);
      });
    } else {
      document.exitFullscreen();
    }
  };

  if (error) {
    return (
      <div className="preview-output error">
        <div className="error-message">{error}</div>
        <button className="fullscreen-btn" onClick={handleToggleFullscreen}>
          {isFullscreen ? 'Exit Fullscreen' : 'Enter Fullscreen'}
        </button>
      </div>
    );
  }

  if (!presentationData) {
    return (
      <div className="preview-output">
        <div className="waiting-screen">
          <div className="waiting-title">TPH Worship Lyrics AI</div>
          <div className="waiting-message">Waiting for song detection...</div>
          <div className="waiting-subtitle">Start listening from the Control Panel</div>
        </div>
        <button className="fullscreen-btn" onClick={handleToggleFullscreen}>
          {isFullscreen ? 'Exit Fullscreen' : 'Enter Fullscreen'}
        </button>
      </div>
    );
  }

  const { title, artist, section, lyrics, confidence } = presentationData;

  return (
    <div className="preview-output">
      <div className="preview-container">
        <div className="preview-header">
          <div className="preview-title">{title}</div>
          {artist && (
            <div className="preview-artist">{artist}</div>
          )}
        </div>

        <div className="preview-section">
          <div className="section-label">{section || 'Verse'}</div>
        </div>

        <div className="preview-lyrics">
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
          <div className="preview-confidence">
            Confidence: {confidence.toFixed(0)}%
          </div>
        )}
      </div>
      
      <button className="fullscreen-btn" onClick={handleToggleFullscreen}>
        {isFullscreen ? 'Exit Fullscreen (F11)' : 'Enter Fullscreen (F11)'}
      </button>
      
      <div className="preview-info">
        <div className="info-item">Preview - What will be shown on projector</div>
        <div className="info-item">Press F11 for fullscreen | Drag window to projector display</div>
      </div>
    </div>
  );
}

export default PreviewOutput;

