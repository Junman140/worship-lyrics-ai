import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import ControlPanel from './components/ControlPanel';
import PresentationDisplay from './components/PresentationDisplay';
import PreviewOutput from './components/PreviewOutput';
import AIMonitoring from './components/AIMonitoring';
import './App.css';

function App() {
  return (
    <Router>
      <Routes>
        <Route path="/control" element={<ControlPanel />} />
        <Route path="/presentation" element={<PresentationDisplay />} />
        <Route path="/preview" element={<PreviewOutput />} />
        <Route path="/monitoring" element={<AIMonitoring />} />
        <Route path="/" element={<Navigate to="/control" replace />} />
      </Routes>
    </Router>
  );
}

export default App;

