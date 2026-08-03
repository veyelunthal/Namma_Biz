import axios from 'axios'

const baseURL = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api').replace(/\/$/, '')

export const api = axios.create({
  baseURL,
  timeout: 20000,
  withCredentials: true,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('namma_biz_token')
  if (token) {
    config.headers = config.headers ?? {}
    config.headers.Authorization = `Bearer ${token}`
  }
  console.info('[Namma Biz API] request', `${config.baseURL}${config.url ?? ''}`)
  return config
})

api.interceptors.response.use(
  (response) => {
    console.info('[Namma Biz API] response', response.status, `${response.config.baseURL}${response.config.url ?? ''}`)
    return response
  },
  (error) => {
    const detail = error?.response?.data?.detail || error?.response?.data?.message || (error?.request && !error?.response ? `Cannot reach the API at ${baseURL}. Confirm that FastAPI is running on port 8000.` : error?.message) || 'Unable to complete your request.'
    console.error('[Namma Biz API] request failed', { url: `${error?.config?.baseURL ?? baseURL}${error?.config?.url ?? ''}`, status: error?.response?.status, detail, error })
    return Promise.reject({ ...error, message: detail })
  }
)

export type Product = {
  id: number
  name: string
  category: string
  purchase_price: number
  selling_price: number
  stock_quantity: number
  minimum_stock: number
  supplier?: string
  expiry_date?: string
}

export type Customer = {
  id: number
  name: string
  phone?: string
  pending_amount: number
  due_date?: string
  notes?: string
}

export const money = (value: number) => `₹${value.toLocaleString('en-IN', { maximumFractionDigits: 0 })}`
