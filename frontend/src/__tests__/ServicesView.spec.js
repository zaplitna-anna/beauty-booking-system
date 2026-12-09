import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'

const { getServices } = vi.hoisted(() => ({
    getServices: vi.fn(),
}))

vi.mock('../services/api', () => ({
    getServices,
}))

import ServicesView from '../views/ServicesView.vue'

const mockServices = [{
        id: 1,
        name: 'Манікюр',
        description: 'Класичний манікюр',
        duration_minutes: 60,
        price: 500,
    },
    {
        id: 2,
        name: 'Педикюр',
        description: 'Догляд за стопами',
        duration_minutes: 90,
        price: 800,
    },
]

describe('ServicesView', () => {
    let wrapper

    const mountComponent = () => mount(ServicesView, {
        global: {
            stubs: {
                RouterLink: {
                    props: ['to'],
                    template: '<a :data-to="JSON.stringify(to)"><slot /></a>',
                },
            },
        },
    })

    beforeEach(() => {
        vi.clearAllMocks()
        getServices.mockResolvedValue(mockServices)
    })

    it('викликає завантаження послуг під час відкриття сторінки', async() => {
        wrapper = mountComponent()
        await flushPromises()

        expect(getServices).toHaveBeenCalledTimes(1)
    })

    it('відображає назви послуг', async() => {
        wrapper = mountComponent()
        await flushPromises()

        expect(wrapper.text()).toContain('Манікюр')
        expect(wrapper.text()).toContain('Педикюр')
    })

    it('відображає описи послуг', async() => {
        wrapper = mountComponent()
        await flushPromises()

        expect(wrapper.text()).toContain('Класичний манікюр')
        expect(wrapper.text()).toContain('Догляд за стопами')
    })

    it('відображає тривалість і вартість послуг', async() => {
        wrapper = mountComponent()
        await flushPromises()

        expect(wrapper.text()).toContain('60 хв')
        expect(wrapper.text()).toContain('90 хв')
        expect(wrapper.text()).toContain('500')
        expect(wrapper.text()).toContain('800')
        expect(wrapper.text()).toContain('грн')
    })

    it('відображає правильну кількість послуг', async() => {
        wrapper = mountComponent()
        await flushPromises()

        expect(wrapper.find('.services-count').text()).toContain('2')
    })

    it('формує правильне посилання для запису на послугу', async() => {
        wrapper = mountComponent()
        await flushPromises()

        const links = wrapper.findAll('.booking-button')

        expect(links).toHaveLength(2)
        expect(links[0].attributes('data-to')).toContain('/booking')
        expect(links[0].attributes('data-to')).toContain('"service":1')
        expect(links[1].attributes('data-to')).toContain('"service":2')
    })

    it('показує повідомлення, якщо послуг немає', async() => {
        getServices.mockResolvedValue([])

        wrapper = mountComponent()
        await flushPromises()

        expect(wrapper.text()).toContain(
            'Майстер поки не додав послуг. Завітайте пізніше.'
        )
        expect(wrapper.find('.service-card').exists()).toBe(false)
    })

    it('показує повідомлення про завантаження', async() => {
        let resolveRequest

        getServices.mockReturnValue(new Promise(resolve => {
            resolveRequest = resolve
        }))

        wrapper = mountComponent()

        expect(wrapper.find('[role="status"]').text()).toContain(
            'Завантажуємо послуги'
        )

        resolveRequest(mockServices)
        await flushPromises()

        expect(wrapper.find('[role="status"]').exists()).toBe(false)
    })

    it('показує помилку, якщо сервер не завантажив послуги', async() => {
        getServices.mockRejectedValue(new Error('Помилка сервера'))

        wrapper = mountComponent()
        await flushPromises()

        expect(wrapper.find('[role="alert"]').text()).toContain(
            'Помилка сервера'
        )
    })

    it('повторно завантажує послуги після натискання кнопки', async() => {
        getServices
            .mockRejectedValueOnce(new Error('Помилка сервера'))
            .mockResolvedValueOnce(mockServices)

        wrapper = mountComponent()
        await flushPromises()

        await wrapper.find('.retry-button').trigger('click')
        await flushPromises()

        expect(getServices).toHaveBeenCalledTimes(2)
        expect(wrapper.text()).toContain('Манікюр')
        expect(wrapper.find('[role="alert"]').exists()).toBe(false)
    })

    it('показує помилку, якщо сервер повернув не масив послуг', async() => {
        getServices.mockResolvedValue({ services: mockServices })

        wrapper = mountComponent()
        await flushPromises()

        expect(wrapper.find('[role="alert"]').text()).toContain(
            'Сервер повернув невірний список послуг.'
        )
    })
})