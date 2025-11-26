import React, { useState, useRef, useEffect } from 'react';
import { Link } from 'react-router-dom';
import apiService from '../services/api';
import './NoiseReduction.css';

function NoiseReduction() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const [jobId, setJobId] = useState(null);
  const [processingStatus, setProcessingStatus] = useState('idle'); // idle, uploaded, processing, completed, failed
  const [aggressiveMode, setAggressiveMode] = useState(false);
  const [outputFormat, setOutputFormat] = useState('wav');
  const [error, setError] = useState('');
  const [processingResult, setProcessingResult] = useState(null);
  const fileInputRef = useRef(null);
  const [beforeAudioUrl, setBeforeAudioUrl] = useState(null);
  const [afterAudioUrl, setAfterAudioUrl] = useState(null);

  // Poll for processing status
  useEffect(() => {
    if (!jobId || processingStatus === 'completed' || processingStatus === 'failed') {
      return;
    }

    const interval = setInterval(() => {
      apiService.getNoiseReductionStatus(jobId)
        .then(response => {
          const status = response.data.status;
          setProcessingStatus(status);
          
          if (status === 'completed') {
            setProcessingResult(response.data.result);
            // Generate download URL for after audio preview
            setAfterAudioUrl(`http://localhost:5000/api/noise-reduction/download/${jobId}`);
          } else if (status === 'failed') {
            setError(response.data.error || 'Processing failed');
          }
        })
        .catch(error => {
          console.error('Error checking status:', error);
        });
    }, 2000); // Poll every 2 seconds

    return () => clearInterval(interval);
  }, [jobId, processingStatus]);

  const handleDragEnter = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);

    const files = e.dataTransfer.files;
    if (files.length > 0) {
      handleFileSelect(files[0]);
    }
  };

  const handleFileSelect = (file) => {
    setError('');
    setProcessingStatus('idle');
    setJobId(null);
    setProcessingResult(null);
    setAfterAudioUrl(null);

    // Validate file type
    const validExtensions = ['wav', 'mp3', 'flac', 'm4a', 'ogg', 'wma'];
    const fileExtension = file.name.split('.').pop().toLowerCase();
    
    if (!validExtensions.includes(fileExtension)) {
      setError(`Invalid file type. Allowed: ${validExtensions.join(', ')}`);
      return;
    }

    // Validate file size (50MB max)
    const maxSizeMB = 50;
    if (file.size > maxSizeMB * 1024 * 1024) {
      setError(`File too large. Maximum size: ${maxSizeMB}MB`);
      return;
    }

    setSelectedFile(file);

    // Create preview URL for before audio
    const url = URL.createObjectURL(file);
    setBeforeAudioUrl(url);
  };

  const handleFileInputChange = (e) => {
    if (e.target.files.length > 0) {
      handleFileSelect(e.target.files[0]);
    }
  };

  const handleUpload = () => {
    if (!selectedFile) {
      setError('Please select a file first');
      return;
    }

    setError('');
    setProcessingStatus('uploading');

    apiService.uploadAudioForNoiseReduction(selectedFile)
      .then(response => {
        const newJobId = response.data.job_id;
        setJobId(newJobId);
        setProcessingStatus('uploaded');
        
        // Start processing automatically
        handleProcess(newJobId);
      })
      .catch(error => {
        setError(error.response?.data?.message || 'Upload failed');
        setProcessingStatus('failed');
      });
  };

  const handleProcess = (id = jobId) => {
    if (!id) {
      setError('No job ID available');
      return;
    }

    setError('');
    setProcessingStatus('processing');

    apiService.processNoiseReduction(id, aggressiveMode, outputFormat)
      .then(response => {
        // Status will be updated by polling
      })
      .catch(error => {
        setError(error.response?.data?.message || 'Processing failed');
        setProcessingStatus('failed');
      });
  };

  const handleDownload = () => {
    if (!jobId) {
      return;
    }

    apiService.downloadProcessedAudio(jobId)
      .then(response => {
        // Create blob URL and trigger download
        const blob = new Blob([response.data], { type: 'audio/wav' });
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = selectedFile ? `cleaned_${selectedFile.name}` : 'cleaned_audio.wav';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(url);
      })
      .catch(error => {
        setError('Download failed');
      });
  };

  const handleReset = () => {
    setSelectedFile(null);
    setJobId(null);
    setProcessingStatus('idle');
    setError('');
    setProcessingResult(null);
    setBeforeAudioUrl(null);
    setAfterAudioUrl(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  return (
    <div className="noise-reduction">
      <header className="noise-reduction-header">
        <h1>Audio Noise Reduction</h1>
        <div className="header-links">
          <Link to="/control" className="header-link">
            Control Panel
          </Link>
          <Link to="/preview" target="_blank" className="header-link">
            Preview Output
          </Link>
          <Link to="/presentation" target="_blank" className="header-link">
            Presentation Mode
          </Link>
        </div>
      </header>

      <div className="noise-reduction-content">
        <div className="upload-section">
          <h2>Upload Audio File</h2>
          
          <div
            className={`upload-area ${isDragging ? 'dragging' : ''} ${selectedFile ? 'has-file' : ''}`}
            onDragEnter={handleDragEnter}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept="audio/*"
              onChange={handleFileInputChange}
              style={{ display: 'none' }}
            />
            
            {selectedFile ? (
              <div className="file-info">
                <div className="file-icon">📄</div>
                <div className="file-details">
                  <div className="file-name">{selectedFile.name}</div>
                  <div className="file-size">
                    {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB
                  </div>
                </div>
                <button className="btn btn-small" onClick={(e) => { e.stopPropagation(); handleReset(); }}>
                  Remove
                </button>
              </div>
            ) : (
              <div className="upload-placeholder">
                <div className="upload-icon">📤</div>
                <div className="upload-text">
                  <p>Drag and drop your audio file here</p>
                  <p>or click to browse</p>
                </div>
                <div className="upload-formats">
                  Supported: WAV, MP3, FLAC, M4A, OGG, WMA (Max 50MB)
                </div>
              </div>
            )}
          </div>

          {error && (
            <div className="error-message">{error}</div>
          )}
        </div>

        {selectedFile && processingStatus === 'idle' && (
          <div className="options-section">
            <h2>Processing Options</h2>
            
            <div className="option-group">
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  checked={aggressiveMode}
                  onChange={(e) => setAggressiveMode(e.target.checked)}
                />
                <span>Aggressive Mode</span>
                <span className="option-hint">
                  (More noise reduction, may affect quality)
                </span>
              </label>
            </div>

            <div className="option-group">
              <label className="select-label">
                Output Format:
                <select
                  value={outputFormat}
                  onChange={(e) => setOutputFormat(e.target.value)}
                >
                  <option value="wav">WAV (Lossless)</option>
                  <option value="mp3">MP3 (Compressed)</option>
                </select>
              </label>
            </div>

            <button className="btn btn-primary btn-large" onClick={handleUpload}>
              Process Audio
            </button>
          </div>
        )}

        {processingStatus !== 'idle' && (
          <div className="processing-section">
            <h2>Processing Status</h2>
            
            <div className={`status-indicator ${processingStatus}`}>
              {processingStatus === 'uploading' && (
                <>
                  <div className="spinner"></div>
                  <span>Uploading...</span>
                </>
              )}
              {processingStatus === 'uploaded' && (
                <>
                  <div className="status-icon">✓</div>
                  <span>Uploaded - Starting processing...</span>
                </>
              )}
              {processingStatus === 'processing' && (
                <>
                  <div className="spinner"></div>
                  <span>Processing audio... This may take a few minutes</span>
                </>
              )}
              {processingStatus === 'completed' && (
                <>
                  <div className="status-icon success">✓</div>
                  <span>Processing completed!</span>
                </>
              )}
              {processingStatus === 'failed' && (
                <>
                  <div className="status-icon error">✗</div>
                  <span>Processing failed</span>
                </>
              )}
            </div>

            {processingResult && (
              <div className="processing-results">
                <div className="result-item">
                  <span className="result-label">Original Length:</span>
                  <span className="result-value">
                    {processingResult.original_length?.toFixed(2)} seconds
                  </span>
                </div>
                <div className="result-item">
                  <span className="result-label">Sample Rate:</span>
                  <span className="result-value">{processingResult.sample_rate} Hz</span>
                </div>
                <div className="result-item">
                  <span className="result-label">Speech Segments:</span>
                  <span className="result-value">
                    {processingResult.speech_segments_detected} detected
                  </span>
                </div>
              </div>
            )}
          </div>
        )}

        {(beforeAudioUrl || afterAudioUrl) && (
          <div className="preview-section">
            <h2>Audio Preview</h2>
            <div className="preview-players">
              {beforeAudioUrl && (
                <div className="audio-preview">
                  <h3>Before</h3>
                  <audio controls src={beforeAudioUrl} />
                </div>
              )}
              {afterAudioUrl && processingStatus === 'completed' && (
                <div className="audio-preview">
                  <h3>After</h3>
                  <audio controls src={afterAudioUrl} />
                </div>
              )}
            </div>
          </div>
        )}

        {processingStatus === 'completed' && (
          <div className="download-section">
            <button className="btn btn-success btn-large" onClick={handleDownload}>
              Download Cleaned Audio
            </button>
            <button className="btn btn-secondary" onClick={handleReset}>
              Process Another File
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

export default NoiseReduction;

