import { computed, ref } from 'vue'
import {
  getMe,
  isAuthenticated,
  login as loginRequest,
  logout as clearSession,
  register as registerRequest,
} from './api'

const currentUser = ref(null)
const sessionLoading = ref(false)
const sessionReady = ref(false)
let currentUserRequest = null

export function isAdminUser(user) {
  return user?.role === 'adm'
}

export function isCustomerUser(user) {
  return user?.role === 'usuario'
}

async function fetchCurrentUser() {
  if (!isAuthenticated()) {
    currentUser.value = null
    sessionReady.value = true
    return null
  }

  if (currentUserRequest) {
    return currentUserRequest
  }

  sessionLoading.value = true
  currentUserRequest = getMe()
    .then((user) => {
      currentUser.value = user
      sessionReady.value = true
      return user
    })
    .catch((error) => {
      if (error?.status === 401) {
        currentUser.value = null
        sessionReady.value = true
        return null
      }

      sessionReady.value = true
      throw error
    })
    .finally(() => {
      sessionLoading.value = false
      currentUserRequest = null
    })

  return currentUserRequest
}

export async function ensureCurrentUser(force = false) {
  if (!isAuthenticated()) {
    currentUser.value = null
    sessionReady.value = true
    return null
  }

  if (!force && currentUser.value) {
    sessionReady.value = true
    return currentUser.value
  }

  return fetchCurrentUser()
}

export async function refreshCurrentUser() {
  return ensureCurrentUser(true)
}

export async function loginWithCredentials(credentials) {
  const response = await loginRequest(credentials.email, credentials.password)
  await refreshCurrentUser()
  return response
}

export async function registerAccount(payload) {
  const response = await registerRequest(payload.name, payload.email, payload.password)

  if (response.access_token) {
    await refreshCurrentUser()
  }

  return response
}

export function logout() {
  clearSession()
  currentUser.value = null
  sessionReady.value = true
}

export function useSession() {
  return {
    currentUser,
    isAdmin: computed(() => isAdminUser(currentUser.value)),
    isCustomer: computed(() => isCustomerUser(currentUser.value)),
    isLoggedIn: computed(() => currentUser.value !== null || isAuthenticated()),
    sessionLoading,
    sessionReady,
  }
}
