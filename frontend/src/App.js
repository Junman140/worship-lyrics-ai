import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import ControlPanel from './components/ControlPanel';
import Presentation from './components/Presentation';
import PresentationDisplay from './components/PresentationDisplay';
import OutputDisplay from './components/OutputDisplay';
import PreviewOutput from './components/PreviewOutput';
import AIMonitoring from './components/AIMonitoring';
import NoiseReduction from './components/NoiseReduction';
import './App.css';

function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<ControlPanel />} />
        <Route path="/presentation" element={<Presentation />} />
        <Route path="/presentation-display" element={<PresentationDisplay />} />
        <Route path="/output-display" element={<OutputDisplay />} />
        <Route path="/preview" element={<PreviewOutput />} />
        <Route path="/monitoring" element={<AIMonitoring />} />
        <Route path="/noise-reduction" element={<NoiseReduction />} />
      </Routes>
    </Router>
  );
}

export default App;

