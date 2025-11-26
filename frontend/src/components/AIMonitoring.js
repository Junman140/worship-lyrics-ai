import React, { useState, useEffect } from 'react';
import apiService from '../services/api';
import './AIMonitoring.css';

function AIMonitoring() {
  const [isListening, setIsListening] = useState(false);
  const [currentSong, setCurrentSong] = useState(null);
  const [transcription, setTranscription] = useState('');
  const [confidence, setConfidence] = useState(0);
  const [detectionHistory, setDetectionHistory] = useState([]);
  const [status, setStatus] = useState('Idle');
  const [audioLevel, setAudioLevel] = useState(0);
  const [matchDetails, setMatchDetails] = useState(null);
  const [systemInfo, setSystemInfo] = useState({
    sttEngine: 'Unknown',
    updateRate: '~2 updates/sec',
    sampleRate: '16 kHz',
    matchingAlgorithm: 'RapidFuzz'
  });

  useEffect(() => {
    // Fetch system info on mount
    apiService.health()
      .then(response => {
        if (response.data) {
          setSystemInfo(prev => ({
            ...prev,
            sttEngine: response.data.stt_engine || 'Unknown',
            songsLoaded: response.data.songs_loaded || 0
          }));
        }
      })
      .catch(() => {});

    // Poll for current song and status updates
    const interval = setInterval(() => {
      apiService.getCurrentSong()
        .then(response => {
          const data = response.data;
          
          if (data.status === 'found' && data.song) {
            setCurrentSong(data.song);
            setTranscription(data.transcription || '');
            setConfidence(data.song.confidence || 0);
            setStatus(`Detected - ${data.song.confidence?.toFixed(0) || 0}% confidence`);
            setMatchDetails({
              matched_line: data.song.matched_line,
              section: data.song.section,
              next_section: data.song.next_section
            });
            
            // Add to history
            if (data.song.title) {
              setDetectionHistory(prev => {
                const newEntry = {
                  timestamp: new Date().toLocaleTimeString(),
                  song: data.song.title,
                  section: data.song.section,
                  confidence: data.song.confidence
                };
                // Keep last 10 entries
                return [newEntry, ...prev.slice(0, 9)];
              });
            }
          } else if (data.transcription) {
            setTranscription(data.transcription);
            setStatus('Listening - No match found');
            setConfidence(0);
            setMatchDetails(null);
          } else {
            setStatus(isListening ? 'Listening...' : 'Idle');
            setConfidence(0);
          }
        })
        .catch(error => {
          console.error('Error fetching status:', error);
          setStatus('Error connecting to server');
        });
      
      // Check listening status
      apiService.health()
        .then(response => {
          setIsListening(response.data.listening || false);
        })
        .catch(() => {});
    }, 500); // Poll every 500ms

    return () => clearInterval(interval);
  }, [isListening]);

  // Simulate audio level (in real implementation, this would come from backend)
  useEffect(() => {
    if (isListening) {
      const audioInterval = setInterval(() => {
        setAudioLevel(Math.random() * 100);
      }, 200);
      return () => clearInterval(audioInterval);
    } else {
      setAudioLevel(0);
    }
  }, [isListening]);

  const getStatusColor = () => {
    if (confidence >= 80) return '#27ae60';
    if (confidence >= 50) return '#f39c12';
    if (isListening) return '#3498db';
    return '#95a5a6';
  };

  return (
    <div className="ai-monitoring">
      <header className="monitoring-header">
        <h1>AI Monitoring Dashboard</h1>
        <div className={`status-indicator ${isListening ? 'active' : ''}`}>
          <span className="status-dot"></span>
          {status}
        </div>
      </header>

      <div className="monitoring-content">
        <div className="monitoring-grid">
          {/* Detection Status */}
          <div className="monitoring-card">
            <h2>Detection Status</h2>
            <div className="status-display">
              <div className="status-item">
                <span className="label">Status:</span>
                <span className="value" style={{ color: getStatusColor() }}>
                  {status}
                </span>
              </div>
              <div className="status-item">
                <span className="label">Listening:</span>
                <span className={`value ${isListening ? 'listening' : ''}`}>
                  {isListening ? 'Active' : 'Inactive'}
                </span>
              </div>
              <div className="status-item">
                <span className="label">Confidence:</span>
                <span className="value confidence-value" style={{ color: getStatusColor() }}>
                  {confidence.toFixed(0)}%
                </span>
              </div>
              <div className="confidence-bar-large">
                <div
                  className="confidence-fill-large"
                  style={{
                    width: `${confidence}%`,
                    backgroundColor: getStatusColor()
                  }}
                />
              </div>
            </div>
          </div>

          {/* Audio Input */}
          <div className="monitoring-card">
            <h2>Audio Input</h2>
            <div className="audio-level-container">
              <div className="audio-level-label">Input Level</div>
              <div className="audio-level-bar">
                <div
                  className="audio-level-fill"
                  style={{
                    width: `${audioLevel}%`,
                    backgroundColor: audioLevel > 80 ? '#e74c3c' : audioLevel > 50 ? '#f39c12' : '#27ae60'
                  }}
                />
              </div>
              <div className="audio-level-value">{audioLevel.toFixed(0)}%</div>
            </div>
            {isListening && (
              <div className="audio-active-indicator">
                <span className="pulse-dot"></span>
                Recording audio...
              </div>
            )}
          </div>

          {/* Current Detection */}
          {currentSong && (
            <div className="monitoring-card current-detection">
              <h2>Current Detection</h2>
              <div className="detection-details">
                <div className="detection-item">
                  <span className="label">Song:</span>
                  <span className="value song-title">{currentSong.title}</span>
                </div>
                <div className="detection-item">
                  <span className="label">Artist:</span>
                  <span className="value">{currentSong.artist}</span>
                </div>
                <div className="detection-item">
                  <span className="label">Section:</span>
                  <span className="value section-badge">{currentSong.section || 'N/A'}</span>
                </div>
                {matchDetails && (
                  <>
                    <div className="detection-item">
                      <span className="label">Matched Line:</span>
                      <span className="value matched-text">"{matchDetails.matched_line}"</span>
                    </div>
                    {matchDetails.next_section && (
                      <div className="detection-item">
                        <span className="label">Next Section:</span>
                        <span className="value next-section-badge">{matchDetails.next_section}</span>
                      </div>
                    )}
                  </>
                )}
              </div>
            </div>
          )}

          {/* Transcription */}
          <div className="monitoring-card transcription-card">
            <h2>Live Transcription</h2>
            <div className="transcription-container">
              {transcription ? (
                <div className="transcription-text">{transcription}</div>
              ) : (
                <div className="transcription-empty">
                  {isListening ? 'Listening for audio...' : 'Start listening to see transcription'}
                </div>
              )}
            </div>
          </div>

          {/* Detection History */}
          <div className="monitoring-card history-card">
            <h2>Detection History</h2>
            <div className="history-container">
              {detectionHistory.length > 0 ? (
                <div className="history-list">
                  {detectionHistory.map((entry, index) => (
                    <div key={index} className="history-item">
                      <div className="history-time">{entry.timestamp}</div>
                      <div className="history-song">{entry.song}</div>
                      <div className="history-section">{entry.section}</div>
                      <div className="history-confidence">{entry.confidence.toFixed(0)}%</div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="history-empty">No detections yet</div>
              )}
            </div>
          </div>

          {/* System Info */}
          <div className="monitoring-card system-info">
            <h2>System Information</h2>
            <div className="system-details">
              <div className="system-item">
                <span className="label">STT Engine:</span>
                <span className="value">{systemInfo.sttEngine}</span>
              </div>
              <div className="system-item">
                <span className="label">Matching Algorithm:</span>
                <span className="value">{systemInfo.matchingAlgorithm}</span>
              </div>
              <div className="system-item">
                <span className="label">Songs Loaded:</span>
                <span className="value">{systemInfo.songsLoaded || 0}</span>
              </div>
              <div className="system-item">
                <span className="label">Update Rate:</span>
                <span className="value">{systemInfo.updateRate}</span>
              </div>
              <div className="system-item">
                <span className="label">Audio Sample Rate:</span>
                <span className="value">{systemInfo.sampleRate}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default AIMonitoring;

