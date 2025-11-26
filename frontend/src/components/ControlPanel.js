import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import './ControlPanel.css';

function ControlPanel() {
  const navigate = useNavigate();

  return (
    <div className="control-panel-home">
      <div className="home-container">
        <header className="home-header">
          <h1>Worship Lyrics AI</h1>
          <p className="home-subtitle">Professional Presentation System</p>
        </header>

        <div className="home-navigation">
          <div className="nav-card primary" onClick={() => navigate('/presentation')}>
            <div className="nav-icon">🎯</div>
            <h2>Presentation</h2>
            <p>Main workspace with slide management and controls</p>
            <div className="nav-arrow">→</div>
          </div>

          <div className="nav-card" onClick={() => window.open('/noise-reduction', '_blank')}>
            <div className="nav-icon">🎵</div>
            <h2>Noise Reduction</h2>
            <p>Process and clean audio files</p>
            <div className="nav-arrow">→</div>
          </div>
        </div>

        <div className="home-footer">
          <p>System Status: <span className="status-online">Online</span></p>
        </div>
      </div>
    </div>
  );
}

export default ControlPanel;
