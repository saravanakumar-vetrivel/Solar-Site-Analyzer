import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 15000,
})

export const siteApi = {
  async getSites(params = {}) {
    const clean = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined)
    )
    const { data } = await api.get('/sites', { params: clean })
    return data
  },

  async getSiteDetail(siteId) {
    const { data } = await api.get(`/sites/${siteId}`)
    return data
  },

  async getStatistics() {
    const { data } = await api.get('/statistics')
    return data
  },

  async getWeights() {
    const { data } = await api.get('/weights')
    return data.weights
  },

  async recalculate(weights) {
    const { data } = await api.post('/analyze', { weights })
    return data
  },

  async analyzeCustomArea(payload) {
    const { data } = await api.post('/analyze/custom-area', payload)
    return data
  },

  getExportUrl(format = 'csv', filters = {}) {
    const qs = new URLSearchParams({ format })
    if (filters.min_score !== undefined && filters.min_score !== '') {
      qs.set('min_score', filters.min_score)
    }
    if (filters.max_score !== undefined && filters.max_score !== '') {
      qs.set('max_score', filters.max_score)
    }
    if (filters.land_type) {
      qs.set('land_type', filters.land_type)
    }
    const base = import.meta.env.VITE_API_BASE_URL || '/api'
    return `${base}/export?${qs.toString()}`
  },
}
