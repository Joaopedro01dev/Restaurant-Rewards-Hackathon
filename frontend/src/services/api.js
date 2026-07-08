import { getToken } from './auth'

const API_URL = 'http://localhost:5000'

async function request(path, options = {}) {
  const token = getToken()
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers,
  })

  const contentType = response.headers.get('content-type') || ''
  const body = contentType.includes('application/json')
    ? await response.json()
    : await response.text()

  if (!response.ok) {
    const error = new Error(`Request failed with status ${response.status}`)
    error.status = response.status
    error.body = body
    throw error
  }

  return body
}

export function get(path, options) {
  return request(path, { ...options, method: 'GET' })
}

export function post(path, data, options) {
  return request(path, {
    ...options,
    method: 'POST',
    body: JSON.stringify(data),
  })
}
