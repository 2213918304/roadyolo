import axios from 'axios'

const _axios = axios.create({ baseURL: '/api', timeout: 30000 })

const api: {
  get(url: string, config?: any): Promise<any>
  post(url: string, data?: any, config?: any): Promise<any>
  patch(url: string, data?: any, config?: any): Promise<any>
  delete(url: string, config?: any): Promise<any>
  interceptors: typeof _axios.interceptors
} = _axios as any

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (r) => r.data,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(err.response?.data?.detail || err.message)
  },
)

export default api

export const authApi = {
  login: (username: string, password: string) => {
    const form = new FormData()
    form.append('username', username)
    form.append('password', password)
    return api.post('/auth/login', form)
  },
  me: () => api.get('/auth/me'),
  register: (data: any) => api.post('/auth/register', data),
}

export const defectApi = {
  list: (params?: any) => api.get('/defects', { params }),
  get: (id: number) => api.get(`/defects/${id}`),
  create: (data: any) => api.post('/defects', data),
  update: (id: number, data: any) => api.patch(`/defects/${id}`, data),
  delete: (id: number) => api.delete(`/defects/${id}`),
  map: (params?: any) => api.get('/defects/map', { params }),
  stats: () => api.get('/defects/stats'),
  uploadRepairImage: (id: number, file: File, notes: string) => {
    const form = new FormData()
    form.append('file', file)
    form.append('notes', notes)
    return api.post(`/defects/${id}/repair-image`, form)
  },
}

export const taskApi = {
  list: (params?: any) => api.get('/tasks', { params }),
  get: (id: number) => api.get(`/tasks/${id}`),
  create: (data: any) => api.post('/tasks', data),
  update: (id: number, data: any) => api.patch(`/tasks/${id}`, data),
}

export const statsApi = {
  overview: () => api.get('/stats/overview'),
  trend: (days?: number) => api.get('/stats/trend', { params: { days } }),
  byType: () => api.get('/stats/by-type'),
  byDistrict: () => api.get('/stats/by-district'),
  repairEfficiency: () => api.get('/stats/repair-efficiency'),
}

export const userApi = {
  list: (params?: any) => api.get('/users', { params }),
  workers: () => api.get('/users/workers'),
  inspectors: () => api.get('/users/inspectors'),
  update: (id: number, data: any) => api.patch(`/users/${id}`, data),
}

export const detectApi = {
  image: (file: File, conf = 0.25) => {
    const form = new FormData()
    form.append('file', file)
    form.append('conf', String(conf))
    return api.post('/detect/image', form)
  },
  imageGuest: (file: File, conf = 0.25) => {
    const form = new FormData()
    form.append('file', file)
    form.append('conf', String(conf))
    return api.post('/detect/image/guest', form)
  },
}
