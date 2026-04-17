import axios from 'axios'
import { getToken, removeToken } from './auth'

const BASE = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000'

const api = axios.create({ baseURL: BASE })

api.interceptors.request.use(cfg => {
  const token = getToken()
  if (token) cfg.headers.Authorization = `Bearer ${token}`
  return cfg
})

api.interceptors.response.use(
  r => r,
  err => {
    if (err.response?.status === 401) {
      removeToken()
      if (typeof window !== 'undefined') window.location.href = '/'
    }
    return Promise.reject(err)
  }
)

// Auth
export const register = (email: string, password: string, full_name: string) =>
  api.post('/api/auth/register', { email, password, full_name })

export const login = (email: string, password: string) =>
  api.post('/api/auth/login', { email, password })

export const getMe = () => api.get('/api/auth/me')

// Workspaces
export const getWorkspaces = () => api.get('/api/workspaces')

export const createWorkspace = (name: string, description: string) =>
  api.post('/api/workspaces', { name, description })

export const deleteWorkspace = (id: string) =>
  api.delete(`/api/workspaces/${id}`)

// Documents
export const getDocuments = (workspace_id: string) =>
  api.get('/api/documents', { params: { workspace_id } })

export const uploadDocument = (workspace_id: string, file: File) => {
  const fd = new FormData()
  fd.append('workspace_id', workspace_id)
  fd.append('file', file)
  return api.post('/api/documents/upload', fd)
}

export const deleteDocument = (id: string) =>
  api.delete(`/api/documents/${id}`)

// Surveys
export const getSurveys = (workspace_id: string) =>
  api.get('/api/surveys', { params: { workspace_id } })

export const generateSurvey = (workspace_id: string, title: string) =>
  api.post('/api/surveys/generate', { workspace_id, title })

export const getSurvey = (id: string) => api.get(`/api/surveys/${id}`)

export const explainSurvey = (id: string) =>
  api.get(`/api/surveys/${id}/explain`)

// Chat
export const chatQuery = (workspace_id: string, question: string, session_id?: string) =>
  api.post('/api/chat/query', { workspace_id, question, session_id })

export const getChatSessions = (workspace_id: string) =>
  api.get('/api/chat/sessions', { params: { workspace_id } })

export const getSessionMessages = (session_id: string) =>
  api.get(`/api/chat/sessions/${session_id}/messages`)

// Admin
export const getMetrics = () => api.get('/api/admin/metrics')

export const getRetrievalTraces = (workspace_id: string) =>
  api.get('/api/admin/retrieval-traces', { params: { workspace_id } })

export const cancelSurvey = (id: string) =>
  api.post(`/api/surveys/${id}/cancel`)

export default api