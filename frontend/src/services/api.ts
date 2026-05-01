import axios from 'axios'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || ''

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

export interface GenerateRequest {
  text: string
  filename?: string
}

export interface GenerateResponse {
  session_id: string
  status: string
  config?: any
  steps: AgentStep[]
}

export interface AgentStep {
  agent_name: string
  status: 'running' | 'completed' | 'error'
  output?: any
  logs: string[]
  timestamp: string
}

export interface RequirementAnalysis {
  business_type: string
  intents: string[]
  tone: string
  language: string
  key_entities: string[]
  additional_notes?: string
  is_valid_input: boolean
  validation_message?: string
}

export interface ValidationIssue {
  severity: 'error' | 'warning' | 'info'
  node_id: string | null
  message: string
  suggestion: string
}

export interface ValidationIssuesResponse {
  session_id: string
  issues_count: number
  issues: ValidationIssue[]
}

export const ivrApi = {
  // Generate IVR from text
  generateFromText: async (text: string): Promise<GenerateResponse> => {
    const response = await api.post('/api/generate', { text })
    return response.data
  },

  // Generate IVR from file upload
  generateFromFile: async (file: File, text?: string): Promise<GenerateResponse> => {
    const formData = new FormData()
    formData.append('file', file)
    if (text) {
      formData.append('text', text)
    }

    const response = await api.post('/api/generate/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
    return response.data
  },

  // Get session status
  getStatus: async (sessionId: string) => {
    const response = await api.get(`/api/status/${sessionId}`)
    return response.data
  },

  // Get full session
  getSession: async (sessionId: string) => {
    const response = await api.get(`/api/session/${sessionId}`)
    return response.data
  },

  // Export config
  exportConfig: async (sessionId: string) => {
    const response = await api.get(`/api/export/${sessionId}`)
    return response.data
  },

  // Download config
  downloadConfig: (sessionId: string) => {
    window.open(`${API_BASE_URL}/api/export/${sessionId}/download`, '_blank')
  },

  // Quick demo
  quickDemo: async () => {
    const response = await api.post('/api/demo/quick')
    return response.data
  },

  // Health check
  healthCheck: async () => {
    const response = await api.get('/health')
    return response.data
  },

  // Retry a failed step (e.g., optimizer)
  retryStep: async (sessionId: string, stepName: string = 'optimizer'): Promise<GenerateResponse> => {
    const response = await api.post(`/api/retry/${sessionId}`, null, {
      params: { step_name: stepName }
    })
    return response.data
  },

  // Get validation issues for a session
  getValidationIssues: async (sessionId: string): Promise<ValidationIssuesResponse> => {
    const response = await api.get(`/api/validation-issues/${sessionId}`)
    return response.data
  },
}

export default api
