/** API client for backend communication */
import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// API methods
export const apiService = {
  // Health check
  health: () => api.get('/health'),

  // Audio control
  startListening: () => api.post('/start-listening'),
  stopListening: () => api.post('/stop-listening'),

  // Song data
  getCurrentSong: () => api.get('/current-song'),
  getPresentationData: () => api.get('/presentation-data'),
  getSongs: () => api.get('/songs'),
  searchSongs: (query) => api.get('/search-songs', { params: { q: query } }),

  // Manual selection
  selectSong: (songId, section = null) => api.post('/manual-select', {
    song_id: songId,
    section: section,
  }),

  // Metadata
  reloadMetadata: () => api.post('/reload-metadata'),

  // Audio devices
  getAudioDevices: () => api.get('/audio-devices'),
};

export default apiService;

