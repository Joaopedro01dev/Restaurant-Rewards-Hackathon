import { computed, ref } from 'vue'
import { logout as clearToken, isLoggedIn as hasToken, saveToken } from './auth'
import { get, post } from './api'

const MOCK_ADMIN_EMAIL = 'admin@rosso.com'
const MOCK_ADMIN_PASSWORD = 'admin123'
const MOCK_ADMIN_STORAGE_KEY = 'mockAdminSession'
const MOCK_USER_EMAIL = 'user@rosso.com'
const MOCK_USER_PASSWORD = 'user123'
const MOCK_USER_STORAGE_KEY = 'mockUserSession'
const currentUser = ref(null)
const sessionLoading = ref(false)
const sessionReady = ref(false)
let currentUserRequest = null

const isLoggedIn = computed(
  () => currentUser.value !== null || hasToken() || hasMockAdminSession() || hasMockUserSession(),
)
const isAdmin = computed(() => isAdminUser(currentUser.value))

export function isAdminUser(user) {
  return user?.role === 'admin' || user?.email?.toLowerCase() === MOCK_ADMIN_EMAIL
}

function hasMockAdminSession() {
  return localStorage.getItem(MOCK_ADMIN_STORAGE_KEY) === 'true'
}

function hasMockUserSession() {
  return localStorage.getItem(MOCK_USER_STORAGE_KEY) === 'true'
}

function createMockAdminUser() {
  return {
    id: 'mock-admin',
    name: 'Admin Rosso',
    email: MOCK_ADMIN_EMAIL,
    role: 'admin',
    created_at: new Date().toISOString(),
  }
}

function enableMockAdminSession() {
  clearMockUserSession()
  localStorage.setItem(MOCK_ADMIN_STORAGE_KEY, 'true')
  currentUser.value = createMockAdminUser()
  sessionReady.value = true
}

function clearMockAdminSession() {
  localStorage.removeItem(MOCK_ADMIN_STORAGE_KEY)
}

function createMockRegularUser() {
  return {
    id: 'mock-user',
    name: 'Joao Silva',
    email: MOCK_USER_EMAIL,
    role: 'customer',
    created_at: new Date().toISOString(),
  }
}

function enableMockUserSession() {
  clearMockAdminSession()
  localStorage.setItem(MOCK_USER_STORAGE_KEY, 'true')
  currentUser.value = createMockRegularUser()
  sessionReady.value = true
}

function clearMockUserSession() {
  localStorage.removeItem(MOCK_USER_STORAGE_KEY)
}

async function fetchCurrentUser() {
  if (hasMockAdminSession()) {
    currentUser.value = createMockAdminUser()
    sessionReady.value = true
    return currentUser.value
  }

  if (hasMockUserSession()) {
    currentUser.value = createMockRegularUser()
    sessionReady.value = true
    return currentUser.value
  }

  if (!hasToken()) {
    currentUser.value = null
    sessionReady.value = true
    return null
  }

  if (currentUserRequest) {
    return currentUserRequest
  }

  sessionLoading.value = true
  currentUserRequest = get('/users/me')
    .then((user) => {
      currentUser.value = user
      sessionReady.value = true
      return user
    })
    .catch((error) => {
      clearToken()
      currentUser.value = null
      sessionReady.value = true
      throw error
    })
    .finally(() => {
      sessionLoading.value = false
      currentUserRequest = null
    })

  return currentUserRequest
}

export async function ensureCurrentUser() {
  if (hasMockAdminSession()) {
    currentUser.value = createMockAdminUser()
    sessionReady.value = true
    return currentUser.value
  }

  if (hasMockUserSession()) {
    currentUser.value = createMockRegularUser()
    sessionReady.value = true
    return currentUser.value
  }

  if (!hasToken()) {
    currentUser.value = null
    sessionReady.value = true
    return null
  }

  if (currentUser.value) {
    sessionReady.value = true
    return currentUser.value
  }

  return fetchCurrentUser()
}

export async function loginWithCredentials(credentials) {
  if (
    credentials.email?.trim().toLowerCase() === MOCK_ADMIN_EMAIL &&
    credentials.password === MOCK_ADMIN_PASSWORD
  ) {
    enableMockAdminSession()
    return { access_token: 'mock-admin-token' }
  }

  if (
    credentials.email?.trim().toLowerCase() === MOCK_USER_EMAIL &&
    credentials.password === MOCK_USER_PASSWORD
  ) {
    enableMockUserSession()
    return { access_token: 'mock-user-token' }
  }

  const response = await post('/auth/login', credentials)
  saveToken(response.access_token)
  await fetchCurrentUser()
  return response
}

export function logout() {
  clearToken()
  clearMockAdminSession()
  clearMockUserSession()
  currentUser.value = null
  sessionReady.value = true
}

export function useSession() {
  return {
    currentUser,
    isAdmin,
    isLoggedIn,
    sessionLoading,
    sessionReady,
  }
}

export { MOCK_ADMIN_EMAIL }
export { MOCK_ADMIN_PASSWORD }
export { MOCK_USER_EMAIL }
export { MOCK_USER_PASSWORD }
