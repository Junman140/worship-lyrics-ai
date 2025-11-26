import React, { useState, useEffect } from 'react';
import apiService from '../services/api';
import './OutputDisplay.css';

function OutputDisplay() {
  const [presentedSlide, setPresentedSlide] = useState(null);
  const [currentSong, setCurrentSong] = useState(null);

  // Load current output slide
  useEffect(() => {
    const loadSlides = () => {
      apiService.getCurrentSlides()
        .then(response => {
          const data = response.data;
          if (data.slides && data.presented_slide_id) {
            const presented = data.slides.find(s => s.slideId === data.presented_slide_id);
            setPresentedSlide(presented || null);
            
            // Get song info if available (only fetch if song_id changed)
            if (data.current_song_id && (!currentSong || currentSong.id !== data.current_song_id)) {
              apiService.getSongs()
                .then(songsResponse => {
                  const song = songsResponse.data.songs.find(s => s.id === data.current_song_id);
                  if (song) {
                    setCurrentSong(song);
                  }
                })
                .catch(() => {});
            } else if (!data.current_song_id) {
              setCurrentSong(null);
            }
          } else {
            setPresentedSlide(null);
            if (!data.current_song_id) {
              setCurrentSong(null);
            }
          }
        })
        .catch(error => {
          console.error('Error loading output slide:', error);
        });
    };

    // Load immediately
    loadSlides();

    // Then poll every 500ms
    const interval = setInterval(loadSlides, 500);

    return () => clearInterval(interval);
  }, [currentSong]);

  return (
    <div className="output-display">
      <div className="output-display-content">
        {presentedSlide ? (
          <>
            <div className="output-slide-header">
              {currentSong?.artist && (
                <div className="output-slide-artist">{currentSong.artist}</div>
              )}
              <div className="output-slide-section">{presentedSlide.section}</div>
            </div>
            <div className="output-slide-lyrics">
              {presentedSlide.lines.map((line, index) => (
                <div key={index} className="output-lyric-line">{line}</div>
              ))}
            </div>
          </>
        ) : (
          <div className="output-empty-state">
            <div className="output-empty-message">No output</div>
            <div className="output-empty-submessage">Waiting for slide to be presented...</div>
          </div>
        )}
      </div>
    </div>
  );
}

export default OutputDisplay;

