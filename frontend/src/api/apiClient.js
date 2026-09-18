import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

export const getHealth = async () => {
  const res = await apiClient.get('/health');
  return res.data;
};

export const getGraph = async (params = {}) => {
  // Default limit 500
  const res = await apiClient.get('/graph', { params: { limit: 500, ...params } });
  return res.data;
};

export const getPerson = async (id) => {
  const res = await apiClient.get(`/person/${encodeURIComponent(id)}`);
  return res.data;
};

export const getCase = async (id) => {
  const res = await apiClient.get(`/case/${encodeURIComponent(id)}`);
  return res.data;
};

export const getCases = async (params = {}) => {
  const res = await apiClient.get('/cases', { params });
  return res.data;
};

export const getTimeline = async (caseId) => {
  const res = await apiClient.get(`/case/${encodeURIComponent(caseId)}/timeline`);
  return res.data;
};

export const getLinkedCases = async (caseId) => {
  const res = await apiClient.get(`/linked-cases/${encodeURIComponent(caseId)}`);
  return res.data;
};

export const getLeads = async () => {
  const res = await apiClient.get('/leads');
  return res.data;
};

export const getKingpinScores = async (limit = 10) => {
  const res = await apiClient.get('/kingpin-scores', { params: { limit } });
  return res.data;
};

export const getShortestPath = async (fromId, toId) => {
  const res = await apiClient.get('/path', { params: { from: fromId, to: toId } });
  return res.data;
};

export const createAgentSession = async (label) => {
  const res = await apiClient.post('/agent/session', { label });
  return res.data;
};

export const getAgentSessions = async () => {
  const res = await apiClient.get('/agent/sessions');
  return res.data;
};

export const getAgentSession = async (sessionId) => {
  const res = await apiClient.get(`/agent/session/${encodeURIComponent(sessionId)}`);
  return res.data;
};

export const postAgentChat = async (message, sessionId = null) => {
  const payload = { message };
  if (sessionId) payload.session_id = sessionId;
  const res = await apiClient.post('/agent/chat', payload);
  return res.data;
};

export const getMetrics = async () => {
  const res = await apiClient.get('/metrics');
  return res.data;
};

export const getClusters = async () => {
  const res = await apiClient.get('/clusters');
  return res.data;
};

export const searchEntities = async (query) => {
  if (!query || !query.trim()) return { query: '', count: 0, results: [] };
  const res = await apiClient.get('/search', { params: { q: query.trim() } });
  return res.data;
};

export const getWatchlist = async () => {
  const res = await apiClient.get('/watchlist');
  return res.data;
};

export const addToWatchlist = async (payload) => {
  const res = await apiClient.post('/watchlist', payload);
  return res.data;
};

export const removeFromWatchlist = async (entityId) => {
  const res = await apiClient.delete(`/watchlist/${encodeURIComponent(entityId)}`);
  return res.data;
};

export default apiClient;
