const API_BASE_URL = (import.meta.env?.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api')
  .replace(/\/+$/, '')

const TOKEN_KEY = 'beauty_space_token'

export class ApiError extends Error {
  constructor(message, status, data = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.data = data
  }
}

export function getAuthToken() {
  return sessionStorage.getItem(TOKEN_KEY)
}

export function saveAuthToken(token) {
  sessionStorage.setItem(TOKEN_KEY, token)
}

export function removeAuthToken() {
  sessionStorage.removeItem(TOKEN_KEY)
}

function getErrorText(data) {
  if (typeof data === 'string' && data.trim()) return data
  if (Array.isArray(data)) return data.map(getErrorText).join(' ')
  if (data && typeof data === 'object') {
    if (data.detail) return getErrorText(data.detail)
    if (data.message) return getErrorText(data.message)
    return Object.entries(data)
      .map(([key, value]) => `${key === 'non_field_errors' ? '' : key + ': '}${getErrorText(value)}`)
      .join(' ')
  }
  return 'Сталася помилка під час виконання запиту.'
}

export async function apiRequest(path, { method = 'GET', body, auth = true, headers = {} } = {}) {
  const requestHeaders = { ...headers }
  const token = auth ? getAuthToken() : null
  if (token) requestHeaders.Authorization = `Token ${token}`

  const options = { method, headers: requestHeaders }
  if (body !== undefined) {
    if (body instanceof FormData) {
      options.body = body  // Content-Type з boundary виставляє браузер.
    } else {
      requestHeaders['Content-Type'] = 'application/json'
      options.body = JSON.stringify(body)
    }
  }

  let response
  try {
    response = await fetch(`${API_BASE_URL}${path.startsWith('/') ? '' : '/'}${path}`, options)
  } catch {
    throw new ApiError('Немає зв’язку із сервером. Перевірте, чи запущено Django.', 0)
  }

  const raw = await response.text()
  let data = null
  if (raw) {
    try { data = JSON.parse(raw) } catch { data = raw }
  }

  if (!response.ok) {
    throw new ApiError(getErrorText(data), response.status, data)
  }
  return data
}

export const getApiStatus = () => apiRequest('/users/status/', { auth: false })
export const registerClient = (payload) =>
  apiRequest('/users/register/', { method: 'POST', body: payload, auth: false })
export const loginUser = (payload) =>
  apiRequest('/users/login/', { method: 'POST', body: payload, auth: false })
export const getCurrentUser = () => apiRequest('/users/me/')
export const logoutUser = () => apiRequest('/users/logout/', { method: 'POST' })

export const getServices = () => apiRequest('/services/', { auth: false })
export const getMasterProfile = () => apiRequest('/users/master-profile/', { auth: false })

export const getBookingWindow = () =>
  apiRequest('/bookings/window/', { auth: false })

export const getAvailableSlots = ({ service, date }) => {
  const query = new URLSearchParams({ service: String(service), date })
  return apiRequest(`/bookings/available-slots/?${query}`, { auth: false })
}

export const createBooking = ({ service, date, start_time }) =>
  apiRequest('/bookings/create/', {
    method: 'POST',
    body: { service, date, start_time },
  })

export const getMyBookings = () => apiRequest('/bookings/my/')

export const cancelBooking = (id) =>
  apiRequest(`/bookings/${encodeURIComponent(id)}/cancel/`, { method: 'POST' })

export const getMasterServices = () => apiRequest('/services/master/')
export const createService = (payload) =>
  apiRequest('/services/create/', { method: 'POST', body: payload })
export const updateService = (id, payload) =>
  apiRequest(`/services/${encodeURIComponent(id)}/`, { method: 'PATCH', body: payload })
export const deactivateService = (id) =>
  apiRequest(`/services/${encodeURIComponent(id)}/deactivate/`, { method: 'POST' })
export const activateService = (id) =>
  apiRequest(`/services/${encodeURIComponent(id)}/activate/`, { method: 'POST' })

export const getMasterBookings = () => apiRequest('/bookings/master/')
export const createManualBooking = (payload) =>
  apiRequest('/bookings/manual/', { method: 'POST', body: payload })

export const updateMasterProfile = (payload) =>
  apiRequest('/users/master-profile/', { method: 'PATCH', body: payload })

export const getWeeklySchedule = () => apiRequest('/schedules/weekly/')
export const saveWeeklyScheduleDay = (weekday, intervals) =>
  apiRequest(`/schedules/weekly/${weekday}/`, { method: 'PUT', body: { intervals } })
export const getMasterSchedule = (date) =>
  apiRequest(`/schedules/?${new URLSearchParams({ date })}`)
export const saveDateWorkHours = (date, intervals) =>
  apiRequest('/schedules/working-hours/', { method: 'POST', body: { date, intervals } })
export const setDateDayOff = (date) =>
  apiRequest('/schedules/days-off/', { method: 'POST', body: { date } })
export const resetDateSchedule = (date) =>
  apiRequest(`/schedules/dates/${encodeURIComponent(date)}/`, { method: 'DELETE' })
