import { getToken, isAuthenticated as hasStoredToken, logout as clearToken, setToken } from './auth'

const API_URL = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:5000').replace(/\/$/, '')
let authExpiredNotificationPending = false

function notifyAuthExpired() {
  if (authExpiredNotificationPending) {
    return
  }

  authExpiredNotificationPending = true
  window.dispatchEvent(new CustomEvent('auth-expired'))

  window.setTimeout(() => {
    authExpiredNotificationPending = false
  }, 0)
}

export function getErrorMessage(error, fallback = 'Nao foi possivel concluir a operacao.') {
  if (typeof error?.body === 'string' && error.body.trim() !== '') {
    return error.body
  }

  if (error?.body?.msg) {
    return error.body.msg
  }

  if (error?.message) {
    return error.message
  }

  return fallback
}

export async function apiFetch(path, options = {}) {
  const headers = new Headers(options.headers || {})

  if (!headers.has('Content-Type') && options.body !== undefined) {
    headers.set('Content-Type', 'application/json')
  }

  const token = getToken()
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  let response
  try {
    response = await fetch(`${API_URL}${path}`, {
      ...options,
      headers,
    })
  } catch (error) {
    const networkError = new Error('Backend unavailable. Check if Flask is running.')
    networkError.cause = error
    throw networkError
  }

  const contentType = response.headers.get('content-type') || ''
  const body = contentType.includes('application/json')
    ? await response.json()
    : await response.text()

  if (response.status === 401) {
    clearToken()
    notifyAuthExpired()
  }

  if (!response.ok) {
    const error = new Error(body?.msg || `Request failed with status ${response.status}`)
    error.status = response.status
    error.body = body
    error.authExpired = response.status === 401
    throw error
  }

  return body
}

export function setTokenValue(token) {
  setToken(token)
}

export function getTokenValue() {
  return getToken()
}

export function logout() {
  clearToken()
}

export function isAuthenticated() {
  return hasStoredToken()
}

export function login(email, password) {
  return apiFetch('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  }).then((response) => {
    setToken(response.access_token)
    return response
  })
}

export function register(name, email, password) {
  return apiFetch('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ name, email, password }),
  }).then((response) => {
    if (response.access_token) {
      setToken(response.access_token)
    }

    return response
  })
}

export function getMe() {
  return apiFetch('/users/me')
}

export function getRecommendations() {
  return apiFetch('/recommendations/me?top_k=3')
}

export function getAvailableCoupons() {
  return apiFetch('/coupons/available')
}

export function getMyCoupons() {
  return apiFetch('/coupons/me')
}

export function redeemCoupon(couponId) {
  return apiFetch(`/coupons/${couponId}/redeem`, {
    method: 'POST',
  })
}

export function getMyOrders() {
  return apiFetch('/orders/me')
}

export function getDishes(categoryId) {
  const query = categoryId ? `?category_id=${categoryId}` : ''
  return apiFetch(`/dishes/${query ? query : ''}`.replace(/\/\?/, '?'))
}

export function createOrder(payload) {
  return apiFetch('/orders/', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function getRanking() {
  return apiFetch('/users/ranking')
}

export function getCoupons() {
  return apiFetch('/coupons/')
}

export function createCoupon(payload) {
  return apiFetch('/coupons/', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function updateCoupon(couponId, payload) {
  return apiFetch(`/coupons/${couponId}`, {
    method: 'PUT',
    body: JSON.stringify(payload),
  })
}

export function deleteCoupon(couponId) {
  return apiFetch(`/coupons/${couponId}`, {
    method: 'DELETE',
  })
}
