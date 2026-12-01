import axios from 'axios'

const baseURL = import.meta.env.VITE_API_BASE || '/api/v1'

export const api = axios.create({ baseURL })

api.interceptors.request.use((cfg) => {
  const token = localStorage.getItem('access_token')
  if (token) cfg.headers.Authorization = `Bearer ${token}`
  return cfg
})

api.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err?.response?.status === 401 && !err.config?.url?.includes('/auth/admin/login')) {
      localStorage.clear()
      if (location.pathname !== '/login') location.href = '/login'
    }
    return Promise.reject(err)
  },
)
