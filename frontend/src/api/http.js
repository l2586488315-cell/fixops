import axios from 'axios'
import { ElMessage } from 'element-plus'
import { authStore } from '../stores/auth'

const http = axios.create({
  baseURL: '/api',
  timeout: 15000,
})

http.interceptors.request.use((config) => {
  if (authStore.state.token) {
    config.headers.Authorization = `Bearer ${authStore.state.token}`
  }
  return config
})

http.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const status = error.response?.status
    const detail = error.response?.data?.detail
    let message = typeof detail === 'string' ? detail : '请求失败，请稍后重试'
    if (Array.isArray(detail)) {
      message = detail.map((item) => item.msg).join('；')
    }
    if (status === 401 && !error.config?.url?.includes('/users/login')) {
      authStore.logout()
      if (window.location.pathname !== '/login') {
        window.location.assign(`/login?redirect=${encodeURIComponent(window.location.pathname)}`)
      }
    }
    if (!error.config?.silent) {
      ElMessage.error(message)
    }
    return Promise.reject(error)
  },
)

export function errorMessage(error, fallback = '操作失败，请稍后重试') {
  const detail = error.response?.data?.detail
  if (typeof detail === 'string') return detail
  return fallback
}

export default http
