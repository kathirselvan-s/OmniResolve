import axios from 'axios'

const api = axios.create({ baseURL: '/api/v1' })

// ── Complaints ──────────────────────────────────────────────────────────────
export const getComplaints = (params) => api.get('/complaints', { params })
export const getComplaint = (id) => api.get(`/complaints/${id}`)
export const updateStatus = (id, data) => api.patch(`/complaints/${id}/status`, data)
export const escalateComplaint = (id, data) => api.post(`/complaints/${id}/escalate`, data)
export const getComplaintSLA = (id) => api.get(`/complaints/${id}/sla`)
export const getComplaintMessages = (id) => api.get(`/complaints/${id}/messages`)
export const getCopilot = (id) => api.get(`/complaints/${id}/copilot`)

// ── Customers ───────────────────────────────────────────────────────────────
export const getCustomers = (params) => api.get('/customers', { params })
export const getCustomer360 = (id) => api.get(`/customers/${id}/360`)
export const updatePreferences = (id, data) => api.patch(`/customers/${id}/preferences`, data)

// ── Analytics ───────────────────────────────────────────────────────────────
export const getKPIs = (days) => api.get('/analytics/kpis', { params: { days } })
export const getCategoryTrend = (days) => api.get('/analytics/category-trend', { params: { days } })
export const getSentimentHeatmap = (days) => api.get('/analytics/sentiment-heatmap', { params: { days } })
export const getChannelDistribution = (days) => api.get('/analytics/channel-distribution', { params: { days } })
export const getRootCause = (days) => api.get('/analytics/root-cause', { params: { days } })

// ── Regulatory ──────────────────────────────────────────────────────────────
export const getRegulatoryReport = (period, format = 'json') =>
  api.get('/regulatory/report', { params: { period, format }, responseType: format === 'csv' ? 'blob' : 'json' })
export const getAuditTrail = (params) => api.get('/regulatory/audit', { params })

// ── Compliance ──────────────────────────────────────────────────────────────
export const dncCheck = (data) => api.post('/compliance/dnc-check', data)
export const validateContent = (data) => api.post('/compliance/validate-content', data)

// ── Public ──────────────────────────────────────────────────────────────────
export const submitComplaint = (data) => api.post('/public/submit', data)
export const trackComplaint = (ref) => api.get(`/public/track/${ref}`)

// ── Channels ─────────────────────────────────────────────────────────────────
export const ingestEmail = (data) => api.post('/channels/email/ingest', data)
export const ingestSMS = (data) => api.post('/channels/sms/ingest', data)
export const ingestVoice = (data) => api.post('/channels/voice/ingest', data)
export const ingestSocial = (data) => api.post('/channels/social/ingest', data)

export default api
