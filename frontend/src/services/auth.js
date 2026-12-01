import { shallowRef } from 'vue'
import {
  getAuthToken,
  saveAuthToken,
  removeAuthToken,
  loginUser,
  getCurrentUser,
  logoutUser,
} from './api'

export const currentUser = shallowRef(null)
let pendingUserRequest = null

export async function loadCurrentUser() {
  if (!getAuthToken()) {
    currentUser.value = null
    return null
  }
  if (currentUser.value) return currentUser.value
  if (pendingUserRequest) return pendingUserRequest

  pendingUserRequest = getCurrentUser()
    .then((user) => {
      currentUser.value = user
      return user
    })
    .catch((error) => {
      if (error.status === 401) clearAuth()
      throw error
    })
    .finally(() => { pendingUserRequest = null })

  return pendingUserRequest
}

export async function signIn(credentials) {
  clearAuth()
  const response = await loginUser(credentials)
  if (!response?.token) throw new Error('Сервер не повернув токен авторизації.')
  saveAuthToken(response.token)
  try {
    const user = await getCurrentUser()
    currentUser.value = user
    return user
  } catch (error) {
    clearAuth()
    throw error
  }
}

export function clearAuth() {
  removeAuthToken()
  currentUser.value = null
}

export async function signOut() {
  try {
    if (getAuthToken()) await logoutUser()
  } finally {
    clearAuth()
  }
}
