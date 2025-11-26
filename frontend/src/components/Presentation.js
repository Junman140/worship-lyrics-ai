import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import apiService from '../services/api';
import './Presentation.css';

function Presentation() {
  // State for preview and output windows
  const [previewSlide, setPreviewSlide] = useState(null);
  const [presentedSlide, setPresentedSlide] = useState(null);
  
  // State for slides
  const [slides, setSlides] = useState([]);
  const [currentSong, setCurrentSong] = useState(null);
  const [linesPerSlide, setLinesPerSlide] = useState(2);
  
  // State for active tab
  const [activeTab, setActiveTab] = useState('slides');
  
  // State for AI Listening tab
  const [isListening, setIsListening] = useState(false);
  const [transcription, setTranscription] = useState('');
  const [detectedSong, setDetectedSong] = useState(null);
  
  // State for Songs Library tab
  const [songs, setSongs] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  
  // State for AI Monitoring tab
  const [systemInfo, setSystemInfo] = useState({
    sttEngine: 'N/A',
    sttStatus: 'N/A',
    songsLoaded: 0,
  });

  // Load current slides and states
  useEffect(() => {
    const interval = setInterval(() => {
      apiService.getCurrentSlides()
        .then(response => {
          const data = response.data;
          if (data.slides && data.slides.length > 0) {
            setSlides(data.slides);
            
            // Find preview and presented slides
            const preview = data.slides.find(s => s.slideId === data.preview_slide_id);
            const presented = data.slides.find(s => s.slideId === data.presented_slide_id);
            
            setPreviewSlide(preview || null);
            setPresentedSlide(presented || null);
          }
        })
        .catch(error => {
          console.error('Error loading slides:', error);
        });
    }, 500);

    return () => clearInterval(interval);
  }, []);

  // Poll for AI listening updates
  useEffect(() => {
    if (isListening || activeTab === 'listening') {
      const interval = setInterval(() => {
        apiService.getCurrentSong()
          .then(response => {
            const data = response.data;
            if (data.status === 'found' && data.song) {
              setDetectedSong(data.song);
              setTranscription(data.transcription || '');
            } else if (data.transcription) {
              setTranscription(data.transcription);
              setDetectedSong(null);
            }
          })
          .catch(error => {
            console.error('Error fetching current song:', error);
          });
      }, 1000);

      return () => clearInterval(interval);
    }
  }, [isListening, activeTab]);

  // Load system info
  useEffect(() => {
    apiService.health()
      .then(response => {
        setSystemInfo({
          sttEngine: response.data.stt_engine,
          sttStatus: response.data.stt_status,
          songsLoaded: response.data.songs_loaded,
        });
      })
      .catch(() => {});
  }, []);

  // Load songs for library tab
  useEffect(() => {
    if (activeTab === 'library') {
      apiService.getSongs()
        .then(response => {
          setSongs(response.data.songs || []);
        })
        .catch(error => {
          console.error('Error loading songs:', error);
        });
    }
  }, [activeTab]);

  // Handle slide click (move to preview)
  const handleSlideClick = (slideId) => {
    apiService.setPreviewSlide(slideId)
      .then(response => {
        const slide = slides.find(s => s.slideId === slideId);
        setPreviewSlide(slide);
      })
      .catch(error => {
        console.error('Error setting preview slide:', error);
      });
  };

  // Handle Present button
  const handlePresent = () => {
    if (!previewSlide) return;
    
    apiService.presentSlide(previewSlide.slideId)
      .then(response => {
        setPresentedSlide(previewSlide);
      })
      .catch(error => {
        console.error('Error presenting slide:', error);
      });
  };

  // Handle Remove button
  const handleRemove = () => {
    apiService.removePresentedSlide()
      .then(response => {
        setPresentedSlide(null);
        // Preview stays as is
      })
      .catch(error => {
        console.error('Error removing slide:', error);
      });
  };

  // Handle Previous slide navigation
  const handlePreviousSlide = () => {
    if (!previewSlide || slides.length === 0) return;
    
    const currentIndex = slides.findIndex(s => s.slideId === previewSlide.slideId);
    if (currentIndex > 0) {
      const previousSlide = slides[currentIndex - 1];
      handleSlideClick(previousSlide.slideId);
    }
  };

  // Handle Next slide navigation
  const handleNextSlide = () => {
    if (!previewSlide || slides.length === 0) return;
    
    const currentIndex = slides.findIndex(s => s.slideId === previewSlide.slideId);
    if (currentIndex < slides.length - 1) {
      const nextSlide = slides[currentIndex + 1];
      handleSlideClick(nextSlide.slideId);
    }
  };

  // Handle song selection (generate slides)
  const handleSelectSong = (songId) => {
    apiService.getSongSlides(songId, linesPerSlide)
      .then(response => {
        const data = response.data;
        setSlides(data.slides);
        setCurrentSong(data.song);
        setActiveTab('slides');
        
        // Set first slide as preview
        if (data.slides.length > 0) {
          apiService.setPreviewSlide(data.slides[0].slideId);
          setPreviewSlide(data.slides[0]);
        }
      })
      .catch(error => {
        console.error('Error loading song slides:', error);
      });
  };

  // Handle search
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

  // Handle start/stop listening
  const handleStartListening = () => {
    apiService.startListening()
      .then(response => {
        setIsListening(true);
        setTranscription('');
        setDetectedSong(null);
      })
      .catch(error => {
        console.error('Error starting listening:', error);
      });
  };

  const handleStopListening = () => {
    apiService.stopListening()
      .then(response => {
        setIsListening(false);
      })
      .catch(error => {
        console.error('Error stopping listening:', error);
      });
  };

  // Render tab content
  const renderTabContent = () => {
    switch (activeTab) {
      case 'slides':
        return (
          <div className="slides-tab">
            <div className="slides-header">
              <h3>{currentSong ? `${currentSong.title} - ${currentSong.artist}` : 'No song loaded'}</h3>
              <div className="lines-selector">
                <button
                  className={`lines-btn ${linesPerSlide === 2 ? 'active' : ''}`}
                  onClick={() => {
                    if (currentSong) {
                      setLinesPerSlide(2);
                      handleSelectSong(currentSong.id);
                    }
                  }}
                >
                  2 Lines
                </button>
                <button
                  className={`lines-btn ${linesPerSlide === 4 ? 'active' : ''}`}
                  onClick={() => {
                    if (currentSong) {
                      setLinesPerSlide(4);
                      handleSelectSong(currentSong.id);
                    }
                  }}
                >
                  4 Lines
                </button>
              </div>
            </div>
            <div className="slides-grid">
              {slides.map((slide) => (
                <div
                  key={slide.slideId}
                  className={`slide-thumbnail ${
                    slide.status === 'presented' ? 'presented' :
                    slide.status === 'preview' ? 'preview' : ''
                  }`}
                  onClick={() => handleSlideClick(slide.slideId)}
                >
                  <div className="slide-number">Slide {slide.slideNumber}</div>
                  <div className="slide-section">{slide.section}</div>
                  <div className="slide-preview">
                    {slide.lines.slice(0, 2).map((line, idx) => (
                      <div key={idx} className="slide-line-preview">{line}</div>
                    ))}
                    {slide.lines.length > 2 && <div className="slide-more">...</div>}
                  </div>
                </div>
              ))}
            </div>
          </div>
        );

      case 'listening':
        return (
          <div className="listening-tab">
            <div className="listening-controls">
              {!isListening ? (
                <button className="btn btn-primary" onClick={handleStartListening}>
                  Start Listening
                </button>
              ) : (
                <button className="btn btn-danger" onClick={handleStopListening}>
                  Stop Listening
                </button>
              )}
            </div>
            <div className="transcription-display">
              <h3>Transcription</h3>
              <div className="transcription-text">{transcription || 'No transcription yet...'}</div>
            </div>
            {detectedSong && (
              <div className="detected-song">
                <h3>Detected Song</h3>
                <div className="song-info">
                  <div className="song-title">{detectedSong.title}</div>
                  <div className="song-artist">{detectedSong.artist}</div>
                  <div className="song-section">Section: {detectedSong.section}</div>
                  <div className="song-confidence">Confidence: {detectedSong.confidence?.toFixed(0)}%</div>
                  <button
                    className="btn btn-secondary"
                    onClick={() => handleSelectSong(detectedSong.id)}
                  >
                    Load as Slides
                  </button>
                </div>
              </div>
            )}
          </div>
        );

      case 'library':
        return (
          <div className="library-tab">
            <div className="library-search">
              <input
                type="text"
                className="search-input"
                placeholder="Search songs by title or artist..."
                value={searchQuery}
                onChange={handleSearch}
              />
            </div>
            <div className="songs-list">
              {searchQuery && searchResults.length > 0 ? (
                searchResults.map((song) => (
                  <div
                    key={song.id}
                    className="song-item"
                    onClick={() => handleSelectSong(song.id)}
                  >
                    <div className="song-item-title">{song.title}</div>
                    <div className="song-item-artist">{song.artist}</div>
                  </div>
                ))
              ) : searchQuery && searchResults.length === 0 ? (
                <div className="no-results">No songs found</div>
              ) : (
                songs.slice(0, 50).map((song) => (
                  <div
                    key={song.id}
                    className="song-item"
                    onClick={() => handleSelectSong(song.id)}
                  >
                    <div className="song-item-title">{song.title}</div>
                    <div className="song-item-artist">{song.artist}</div>
                  </div>
                ))
              )}
            </div>
          </div>
        );

      case 'monitoring':
        return (
          <div className="monitoring-tab">
            <div className="monitoring-info">
              <div className="info-item">
                <span className="info-label">STT Engine:</span>
                <span className="info-value">{systemInfo.sttEngine} ({systemInfo.sttStatus})</span>
              </div>
              <div className="info-item">
                <span className="info-label">Songs Loaded:</span>
                <span className="info-value">{systemInfo.songsLoaded}</span>
              </div>
              <div className="info-item">
                <span className="info-label">Listening:</span>
                <span className="info-value">{isListening ? 'Active' : 'Inactive'}</span>
              </div>
            </div>
          </div>
        );

      default:
        return null;
    }
  };

  return (
    <div className="presentation-workspace">
      {/* Top Bar */}
      <header className="presentation-header">
        <div className="header-left">
          <h1>Worship Lyrics AI - Presentation</h1>
        </div>
        <div className="header-right">
          <Link to="/" className="header-link">Home</Link>
          <Link to="/monitoring" target="_blank" className="header-link">Monitoring</Link>
          <button
            className="header-link"
            onClick={() => window.open('/noise-reduction', '_blank')}
          >
            Noise Reduction
          </button>
          <button
            className="header-link output-display-btn"
            onClick={() => {
              const outputWindow = window.open(
                '/output-display',
                'OutputDisplay',
                'width=1920,height=1080,menubar=no,toolbar=no,location=no,status=no,resizable=yes,scrollbars=no'
              );
              if (outputWindow) {
                outputWindow.focus();
              }
            }}
            title="Open output on second display/projector"
          >
            Send Output
          </button>
        </div>
      </header>

      {/* Main Content Area */}
      <div className="presentation-main">
        {/* Preview Window (Left) */}
        <div className="preview-window">
          <div className="window-label">PREVIEW</div>
          <div className="preview-content">
            {previewSlide ? (
              <>
                <div className="slide-header">
                  {currentSong?.artist && (
                    <div className="slide-artist">{currentSong.artist}</div>
                  )}
                  <div className="slide-section-label">{previewSlide.section}</div>
                </div>
                <div className="slide-lyrics">
                  {previewSlide.lines.map((line, index) => (
                    <div key={index} className="lyric-line">{line}</div>
                  ))}
                </div>
              </>
            ) : (
              <div className="empty-state">
                <div className="empty-message">No slide selected</div>
                <div className="empty-submessage">Click a slide thumbnail below to preview</div>
              </div>
            )}
          </div>
        </div>

        {/* Control Buttons (Middle) */}
        <div className="control-buttons">
          <button
            className="control-btn present-btn"
            onClick={handlePresent}
            disabled={!previewSlide}
          >
            PRESENT
          </button>
          <button
            className="control-btn remove-btn"
            onClick={handleRemove}
            disabled={!presentedSlide}
          >
            REMOVE
          </button>
          <button
            className="control-btn nav-btn prev-nav-btn"
            onClick={handlePreviousSlide}
            disabled={!previewSlide || (slides.findIndex(s => s.slideId === previewSlide.slideId) === 0)}
          >
            ◀ PREV
          </button>
          <button
            className="control-btn nav-btn next-nav-btn"
            onClick={handleNextSlide}
            disabled={!previewSlide || (slides.findIndex(s => s.slideId === previewSlide.slideId) === slides.length - 1)}
          >
            NEXT ▶
          </button>
        </div>

        {/* Presentation Output (Right) */}
        <div className="output-window">
          <div className="window-label">OUTPUT</div>
          <div className="output-content">
            {presentedSlide ? (
              <>
                <div className="slide-header">
                  {currentSong?.artist && (
                    <div className="slide-artist">{currentSong.artist}</div>
                  )}
                  <div className="slide-section-label">{presentedSlide.section}</div>
                </div>
                <div className="slide-lyrics">
                  {presentedSlide.lines.map((line, index) => (
                    <div key={index} className="lyric-line">{line}</div>
                  ))}
                </div>
              </>
            ) : (
              <div className="empty-state">
                <div className="empty-message">No slide presented</div>
                <div className="empty-submessage">Click PRESENT to send preview to output</div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Bottom Tabs */}
      <div className="presentation-tabs">
        <div className="tabs-header">
          <button
            className={`tab-btn ${activeTab === 'slides' ? 'active' : ''}`}
            onClick={() => setActiveTab('slides')}
          >
            Slides
          </button>
          <button
            className={`tab-btn ${activeTab === 'listening' ? 'active' : ''}`}
            onClick={() => setActiveTab('listening')}
          >
            AI Listening
          </button>
          <button
            className={`tab-btn ${activeTab === 'library' ? 'active' : ''}`}
            onClick={() => setActiveTab('library')}
          >
            Songs Library
          </button>
          <button
            className={`tab-btn ${activeTab === 'monitoring' ? 'active' : ''}`}
            onClick={() => setActiveTab('monitoring')}
          >
            AI Monitoring
          </button>
        </div>
        <div className="tabs-content">
          {renderTabContent()}
        </div>
      </div>
    </div>
  );
}

export default Presentation;

