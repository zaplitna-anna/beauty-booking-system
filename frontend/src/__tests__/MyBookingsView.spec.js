import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'

const { getMyBookings, cancelBooking, route } = vi.hoisted(() => ({
    getMyBookings: vi.fn(),
    cancelBooking: vi.fn(),
    route: { query: {} },
}))

vi.mock('../services/api', () => ({
    getMyBookings,
    cancelBooking,
}))

vi.mock('vue-router', () => ({
    useRoute: () => route,
}))

import MyBookingsView from '../views/MyBookingsView.vue'

const bookings = [{
        id: 1,
        service_name: 'Манікюр',
        date: '2026-12-10',
        start_time: '10:00:00',
        end_time: '11:00:00',
        status: 'CONFIRMED',
    },
    {
        id: 2,
        service_name: 'Педикюр',
        date: '2026-12-12',
        start_time: '12:00:00',
        end_time: '13:30:00',
        status: 'CANCELLED',
    },
]

describe('MyBookingsView', () => {
    let wrapper

    const mountComponent = async() => {
        wrapper = mount(MyBookingsView, {
            global: {
                stubs: {
                    BookingCard: {
                        props: ['booking'],
                        template: `
                            <div class="booking-card">
                                {{ booking.serviceName }}
                                {{ booking.date }}
                                {{ booking.startTime }}
                                {{ booking.endTime }}
                                {{ booking.status }}
                            </div>
                        `,
                    },
                    RouterLink: {
                        props: ['to'],
                        template: '<a><slot /></a>',
                    },
                },
            },
        })

        await flushPromises()
        return wrapper
    }

    beforeEach(() => {
        vi.clearAllMocks()
        route.query = {}
        window.confirm = vi.fn(() => true)
        getMyBookings.mockResolvedValue(bookings)
        cancelBooking.mockResolvedValue({
            ...bookings[0],
            status: 'CANCELLED',
        })
    })

    it('завантажує записи під час відкриття сторінки', async() => {
        await mountComponent()

        expect(getMyBookings).toHaveBeenCalledTimes(1)
    })

    it('відображає історію записів клієнта', async() => {
        await mountComponent()

        expect(wrapper.text()).toContain('Манікюр')
        expect(wrapper.text()).toContain('Педикюр')
        expect(wrapper.text()).toContain('Історія записів')
    })

    it('відображає загальну кількість записів', async() => {
        await mountComponent()

        expect(wrapper.find('.booking-count').text()).toContain('2')
    })

    it('відображає дату та час записів', async() => {
        await mountComponent()

        expect(wrapper.text()).toContain('10:00')
        expect(wrapper.text()).toContain('11:00')
        expect(wrapper.text()).toContain('12:00')
        expect(wrapper.text()).toContain('13:30')
    })

    it('показує кнопку скасування лише для підтверджених записів', async() => {
        await mountComponent()

        expect(wrapper.findAll('.cancel-button')).toHaveLength(1)
    })

    it('показує повідомлення, якщо записів немає', async() => {
        getMyBookings.mockResolvedValue([])

        await mountComponent()

        expect(wrapper.text()).toContain('Записів поки немає')
        expect(wrapper.text()).toContain('Переглянути послуги')
        expect(wrapper.find('.empty-state').exists()).toBe(true)
    })

    it('показує повідомлення про успішне створення запису', async() => {
        route.query = { created: '1' }

        await mountComponent()

        expect(wrapper.find('[role="status"]').text()).toContain(
            'Запис успішно створено!'
        )
    })

    it('показує помилку, якщо сервер не завантажив записи', async() => {
        getMyBookings.mockRejectedValue(new Error('Помилка сервера'))

        await mountComponent()

        expect(wrapper.find('[role="alert"]').text()).toContain(
            'Помилка сервера'
        )
        expect(wrapper.find('.retry-button').exists()).toBe(true)
    })

    it('повторно завантажує записи після натискання кнопки', async() => {
        getMyBookings
            .mockRejectedValueOnce(new Error('Помилка сервера'))
            .mockResolvedValueOnce(bookings)

        await mountComponent()

        await wrapper.find('.retry-button').trigger('click')
        await flushPromises()

        expect(getMyBookings).toHaveBeenCalledTimes(2)
        expect(wrapper.text()).toContain('Манікюр')
        expect(wrapper.find('[role="alert"]').exists()).toBe(false)
    })

    it('скасовує підтверджений запис після підтвердження користувача', async() => {
        await mountComponent()

        await wrapper.find('.cancel-button').trigger('click')
        await flushPromises()

        expect(window.confirm).toHaveBeenCalledTimes(1)
        expect(cancelBooking).toHaveBeenCalledWith(1)
        expect(wrapper.text()).toContain(
            'Бронювання скасовано. Відповідний час знову доступний.'
        )
        expect(wrapper.find('.cancel-button').exists()).toBe(false)
    })

    it('не скасовує запис, якщо користувач відмовився від підтвердження', async() => {
        window.confirm.mockReturnValue(false)

        await mountComponent()

        await wrapper.find('.cancel-button').trigger('click')
        await flushPromises()

        expect(cancelBooking).not.toHaveBeenCalled()
        expect(wrapper.find('.cancel-button').exists()).toBe(true)
    })

    it('показує помилку, якщо не вдалося скасувати запис', async() => {
        cancelBooking.mockRejectedValue(new Error('Не вдалося скасувати'))

        await mountComponent()

        await wrapper.find('.cancel-button').trigger('click')
        await flushPromises()

        expect(wrapper.find('[role="alert"]').text()).toContain(
            'Не вдалося скасувати'
        )
    })
})