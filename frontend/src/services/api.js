import axios from 'axios'
import { userStoreObj } from '@/stores/users'

const instance = axios.create({
  baseURL: '/api',
  timeout: 5000,
  headers: {
    "Content-Type": "application/json"
  }
})

instance.interceptors.request.use(
  config => {
    // Add any auth headers or other request processing here
    return config
  },
  error => {
    return Promise.reject(error)
  }
)

instance.interceptors.response.use(
  response => {
    return response.data // Directly return the data for easier consumption
  },
  error => {
    // FastAPI gives a list when a field is not valid
    const detail = error.response?.data?.detail
    const errorMessage = (Array.isArray(detail) ? detail[0]?.msg : detail) || error.response?.data?.message || error.message
    console.error('API Error:', errorMessage)
    
    if (error.response?.status === 401) {
      // The token expired, or the account was closed
      const userStore = userStoreObj()
      if (userStore.token) userStore.logout()
    }
    
    return Promise.reject({
      message: errorMessage,
      status: error.response?.status,
      originalError: error
    })
  }
)

export default instance