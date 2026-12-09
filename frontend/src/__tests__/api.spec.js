import { describe, it, expect, vi, beforeEach } from 'vitest'
import * as api from '../services/api'

function mockResponse(data, status = 200) {
    return {
        ok: status >= 200 && status < 300,
        status,
        text: vi.fn().mockResolvedValue(
            typeof data === 'string' ? data : JSON.stringify(data)
        ),
    }
}

describe('API service', () => {
    beforeEach(() => {
        vi.restoreAllMocks()
        sessionStorage.clear()
        vi.stubGlobal('fetch', vi.fn())
    })

    it('формує GET-запит до сервера', async() => {
        fetch.mockResolvedValue(mockResponse({ status: 'ok' }))

        const result = await api.getApiStatus()

        expect(fetch).toHaveBeenCalledTimes(1)
        expect(fetch.mock.calls[0][0]).toContain('/users/status/')
        expect(fetch.mock.calls[0][1].method).toBe('GET')
        expect(result).toEqual({ status: 'ok' })
    })

    it('не додає токен до запитів без авторизації', async() => {
        fetch.mockResolvedValue(mockResponse({ status: 'ok' }))
        sessionStorage.setItem('beauty_space_token', 'test-token')

        await api.getApiStatus()

        expect(fetch.mock.calls[0][1].headers.Authorization).toBeUndefined()
    })

    it('додає токен авторизації до захищеного запиту', async() => {
        fetch.mockResolvedValue(mockResponse({ id: 1 }))
        api.saveAuthToken('test-token')

        await api.getCurrentUser()

        expect(fetch.mock.calls[0][1].headers.Authorization).toBe('Token test-token')
    })

    it('зберігає, отримує та видаляє токен авторизації', () => {
        api.saveAuthToken('abc123')

        expect(api.getAuthToken()).toBe('abc123')

        api.removeAuthToken()

        expect(api.getAuthToken()).toBeNull()
    })

    it('надсилає POST-запит із JSON-даними', async() => {
        fetch.mockResolvedValue(mockResponse({ id: 1 }))

        await api.registerClient({
            email: 'test@example.com',
            password: 'password123',
        })

        const options = fetch.mock.calls[0][1]

        expect(options.method).toBe('POST')
        expect(options.headers['Content-Type']).toBe('application/json')
        expect(JSON.parse(options.body)).toEqual({
            email: 'test@example.com',
            password: 'password123',
        })
    })

    it('обробляє успішну відповідь сервера у форматі JSON', async() => {
        fetch.mockResolvedValue(mockResponse({ id: 5, name: 'Олена' }))

        const result = await api.getCurrentUser()

        expect(result).toEqual({ id: 5, name: 'Олена' })
    })

    it('обробляє звичайну текстову відповідь сервера', async() => {
        fetch.mockResolvedValue(mockResponse('Server is running'))

        const result = await api.getApiStatus()

        expect(result).toBe('Server is running')
    })

    it('повідомляє про помилку сервера з HTTP-статусом', async() => {
        fetch.mockResolvedValue(mockResponse({ detail: 'Доступ заборонено' },
            403
        ))

        await expect(api.getCurrentUser()).rejects.toMatchObject({
            name: 'ApiError',
            message: 'Доступ заборонено',
            status: 403,
        })
    })

    it('формує зрозуміле повідомлення з помилок полів', async() => {
        fetch.mockResolvedValue(mockResponse({ email: ['Некоректна електронна пошта'] },
            400
        ))

        await expect(api.registerClient({ email: 'wrong' }))
            .rejects.toMatchObject({
                message: 'email: Некоректна електронна пошта',
                status: 400,
            })
    })

    it('повідомляє про відсутність зв’язку із сервером', async() => {
        fetch.mockRejectedValue(new Error('Network error'))

        await expect(api.getApiStatus()).rejects.toMatchObject({
            name: 'ApiError',
            message: 'Немає зв’язку із сервером. Перевірте, чи запущено Django.',
            status: 0,
        })
    })

    it('формує правильні параметри запиту доступних годин', async() => {
        fetch.mockResolvedValue(mockResponse({ slots: ['10:00'] }))

        await api.getAvailableSlots({
            service: 2,
            date: '2026-12-10',
        })

        const url = fetch.mock.calls[0][0]

        expect(url).toContain('/bookings/available-slots/')
        expect(url).toContain('service=2')
        expect(url).toContain('date=2026-12-10')
    })

    it('надсилає дані для створення бронювання', async() => {
        fetch.mockResolvedValue(mockResponse({ id: 10 }))

        await api.createBooking({
            service: 2,
            date: '2026-12-10',
            start_time: '10:00',
        })

        const options = fetch.mock.calls[0][1]

        expect(options.method).toBe('POST')
        expect(JSON.parse(options.body)).toEqual({
            service: 2,
            date: '2026-12-10',
            start_time: '10:00',
        })
    })

    it('формує PATCH-запит для оновлення профілю майстра', async() => {
        fetch.mockResolvedValue(mockResponse({ updated: true }))

        await api.updateMasterProfile({
            name: 'Олена',
            last_name: 'Коваль',
        })

        const options = fetch.mock.calls[0][1]

        expect(fetch.mock.calls[0][0]).toContain('/users/master-profile/')
        expect(options.method).toBe('PATCH')
        expect(JSON.parse(options.body)).toEqual({
            name: 'Олена',
            last_name: 'Коваль',
        })
    })

    it('надсилає FormData без встановлення Content-Type вручну', async() => {
        fetch.mockResolvedValue(mockResponse({ uploaded: true }))

        const formData = new FormData()
        formData.append('photo', 'test-photo')

        await api.apiRequest('/users/master-profile/', {
            method: 'PATCH',
            body: formData,
        })

        const options = fetch.mock.calls[0][1]

        expect(options.body).toBe(formData)
        expect(options.headers['Content-Type']).toBeUndefined()
    })

    it('формує правильний запит для збереження тижневого графіка', async() => {
        fetch.mockResolvedValue(mockResponse({ saved: true }))

        await api.saveWeeklyScheduleDay(1, [
            { start_time: '09:00', end_time: '18:00' },
        ])

        const options = fetch.mock.calls[0][1]

        expect(fetch.mock.calls[0][0]).toContain('/schedules/weekly/1/')
        expect(options.method).toBe('PUT')
        expect(JSON.parse(options.body)).toEqual({
            intervals: [
                { start_time: '09:00', end_time: '18:00' },
            ],
        })
    })
})
