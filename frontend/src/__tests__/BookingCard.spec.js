import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import BookingCard from '../components/BookingCard.vue'

describe('BookingCard', () => {
    const booking = {
        serviceName: 'Манікюр',
        status: 'CONFIRMED',
        date: '2026-12-10',
        startTime: '10:00',
        endTime: '11:00',
        customerName: 'Анна',
        customerPhone: '+380991234567',
    }

    it('відображає назву послуги', () => {
        const wrapper = mount(BookingCard, {
            props: { booking },
        })

        expect(wrapper.text()).toContain('Манікюр')
    })

    it('відображає статус підтвердженого запису', () => {
        const wrapper = mount(BookingCard, {
            props: { booking },
        })

        expect(wrapper.text()).toContain('Підтверджено')
    })

    it('відображає статус скасованого запису', () => {
        const wrapper = mount(BookingCard, {
            props: {
                booking: {...booking, status: 'CANCELLED' },
            },
        })

        expect(wrapper.text()).toContain('Скасовано')
    })

    it('відображає статус запису, що очікує підтвердження', () => {
        const wrapper = mount(BookingCard, {
            props: {
                booking: {...booking, status: 'PENDING' },
            },
        })

        expect(wrapper.text()).toContain('Очікує підтвердження')
    })

    it('відображає невідомий статус для некоректного значення', () => {
        const wrapper = mount(BookingCard, {
            props: {
                booking: {...booking, status: 'UNKNOWN' },
            },
        })

        expect(wrapper.text()).toContain('Невідомий статус')
    })

    it('відображає дату та час запису', () => {
        const wrapper = mount(BookingCard, {
            props: { booking },
        })

        expect(wrapper.text()).toContain('2026-12-10')
        expect(wrapper.text()).toContain('10:00–11:00')
    })

    it('не показує дані клієнта за замовчуванням', () => {
        const wrapper = mount(BookingCard, {
            props: { booking },
        })

        expect(wrapper.text()).not.toContain('Анна')
        expect(wrapper.text()).not.toContain('+380991234567')
    })

    it('показує дані клієнта, якщо showCustomer дорівнює true', () => {
        const wrapper = mount(BookingCard, {
            props: {
                booking,
                showCustomer: true,
            },
        })

        expect(wrapper.text()).toContain('Анна')
        expect(wrapper.text()).toContain('+380991234567')
    })
})