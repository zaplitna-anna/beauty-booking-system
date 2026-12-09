import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'

const { getServices, getBookingWindow, getAvailableSlots, createBooking, loadCurrentUser, clearAuth, router, route } = vi.hoisted(() => ({
    getServices: vi.fn(),
    getBookingWindow: vi.fn(),
    getAvailableSlots: vi.fn(),
    createBooking: vi.fn(),
    loadCurrentUser: vi.fn(),
    clearAuth: vi.fn(),
    router: {
        push: vi.fn(),
        resolve: vi.fn(() => ({ fullPath: '/booking?service=1' })),
    },
    route: {
        query: {},
    },
}))

vi.mock('../services/api', () => ({
    getServices,
    getBookingWindow,
    getAvailableSlots,
    createBooking,
}))

vi.mock('../services/auth', () => ({
    loadCurrentUser,
    clearAuth,
}))

vi.mock('vue-router', () => ({
    useRoute: () => route,
    useRouter: () => router,
}))

import BookingView from '../views/BookingView.vue'

const services = [{
        id: 1,
        name: 'Манікюр',
        price: 500,
        duration_minutes: 60,
    },
    {
        id: 2,
        name: 'Педикюр',
        price: 800,
        duration_minutes: 90,
    },
]

const bookingWindow = {
    min_date: '2026-12-01',
    max_date: '2026-12-31',
}

const availableSlots = ['10:00', '11:00', '12:00']

describe('BookingView', () => {
    let wrapper

    const mountComponent = async() => {
        wrapper = mount(BookingView)
        await flushPromises()
        await flushPromises()
        return wrapper
    }

    beforeEach(() => {
        vi.clearAllMocks()

        route.query = {}

        getServices.mockResolvedValue(services)
        getBookingWindow.mockResolvedValue(bookingWindow)
        getAvailableSlots.mockResolvedValue({ slots: availableSlots })
        createBooking.mockResolvedValue({})
        loadCurrentUser.mockResolvedValue({ role: 'CLIENT' })
    })

    it('відображає заголовок сторінки бронювання', async() => {
        await mountComponent()

        expect(wrapper.text()).toContain('Запис на процедуру')
        expect(wrapper.text()).toContain('Деталі запису')
    })

    it('завантажує послуги та доступний період бронювання', async() => {
        await mountComponent()

        expect(getServices).toHaveBeenCalledTimes(1)
        expect(getBookingWindow).toHaveBeenCalledTimes(1)
        expect(wrapper.text()).toContain('Манікюр')
        expect(wrapper.text()).toContain('Педикюр')
    })

    it('відображає межі доступного періоду для вибору дати', async() => {
        await mountComponent()

        const dateInput = wrapper.find('#booking-date')

        expect(dateInput.attributes('min')).toBe('2026-12-01')
        expect(dateInput.attributes('max')).toBe('2026-12-31')
    })

    it('завантажує доступні години для обраної послуги та дати', async() => {
        route.query = {
            service: '1',
            date: '2026-12-10',
        }

        await mountComponent()

        expect(getAvailableSlots).toHaveBeenCalledWith({
            service: '1',
            date: '2026-12-10',
        })

        expect(wrapper.findAll('.time-button')).toHaveLength(3)
    })

    it('відображає інформацію про обрану послугу', async() => {
        route.query = {
            service: '1',
        }

        await mountComponent()

        expect(wrapper.text()).toContain('Манікюр')
        expect(wrapper.text()).toContain('60 хв')
        expect(wrapper.text()).toContain('500 грн')
    })

    it('дозволяє обрати доступний час', async() => {
        route.query = {
            service: '1',
            date: '2026-12-10',
        }

        await mountComponent()

        const timeButton = wrapper.findAll('.time-button')[0]
        await timeButton.trigger('click')

        expect(timeButton.attributes('aria-pressed')).toBe('true')
        expect(wrapper.text()).toContain('10:00')
        expect(wrapper.find('.submit-button').attributes('disabled')).toBeUndefined()
    })

    it('створює запис для авторизованого клієнта', async() => {
        route.query = {
            service: '1',
            date: '2026-12-10',
        }

        await mountComponent()

        await wrapper.findAll('.time-button')[0].trigger('click')
        await wrapper.find('.booking-form').trigger('submit')
        await flushPromises()

        expect(loadCurrentUser).toHaveBeenCalledTimes(1)
        expect(createBooking).toHaveBeenCalledWith({
            service: '1',
            date: '2026-12-10',
            start_time: '10:00',
        })

        expect(router.push).toHaveBeenCalledWith({
            name: 'my-bookings',
            query: { created: '1' },
        })
    })

    it('перенаправляє неавторизованого користувача на вхід', async() => {
        route.query = {
            service: '1',
            date: '2026-12-10',
        }

        loadCurrentUser.mockResolvedValue(null)

        await mountComponent()

        await wrapper.findAll('.time-button')[0].trigger('click')
        await wrapper.find('.booking-form').trigger('submit')
        await flushPromises()

        expect(createBooking).not.toHaveBeenCalled()
        expect(router.push).toHaveBeenCalledWith({
            name: 'login',
            query: { redirect: '/booking?service=1' },
        })
    })

    it('забороняє створення онлайн-запису для майстра', async() => {
        route.query = {
            service: '1',
            date: '2026-12-10',
        }

        loadCurrentUser.mockResolvedValue({ role: 'MASTER' })

        await mountComponent()

        await wrapper.findAll('.time-button')[0].trigger('click')
        await wrapper.find('.booking-form').trigger('submit')
        await flushPromises()

        expect(createBooking).not.toHaveBeenCalled()
        expect(wrapper.text()).toContain(
            'Онлайн-запис доступний лише клієнтам. Увійдіть як клієнт.'
        )
    })

    it('показує помилку, якщо не вдалося завантажити послуги', async() => {
        getServices.mockRejectedValue(new Error('Помилка сервера'))

        await mountComponent()

        expect(wrapper.find('[role="alert"]').text()).toContain('Помилка сервера')
    })

    it('показує помилку, якщо не вдалося створити запис', async() => {
        route.query = {
            service: '1',
            date: '2026-12-10',
        }

        createBooking.mockRejectedValue(new Error('Час уже зайнятий'))

        await mountComponent()

        await wrapper.findAll('.time-button')[0].trigger('click')
        await wrapper.find('.booking-form').trigger('submit')
        await flushPromises()

        expect(wrapper.find('[role="alert"]').text()).toContain('Час уже зайнятий')
    })
})