import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'

const request = axios.create({
  baseURL: '',
  timeout: 15000,
})

request.interceptors.request.use((config) => {
  const token = localStorage.getItem('sg_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

request.interceptors.response.use(
  (response) => {
    const res = response.data
    if (res && typeof res.code === 'number') {
      if (res.code === 0) {
        return res.data
      }
      if (res.code === 2001) {
        localStorage.removeItem('sg_token')
        router.push(`/login?redirect=${encodeURIComponent(router.currentRoute.value.fullPath)}`)
      }
      ElMessage.error(res.message || '操作失败')
      return Promise.reject(res)
    }
    return res
  },
  (error) => {
    if (error.response && error.response.status === 401) {
      localStorage.removeItem('sg_token')
      router.push(`/login?redirect=${encodeURIComponent(router.currentRoute.value.fullPath)}`)
      ElMessage.error('登录已过期，请重新登录')
    } else {
      ElMessage.error(error.response?.data?.message || '网络异常，请稍后重试')
    }
    return Promise.reject(error)
  }
)

export default request