import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'

const {
    getMasterServices,
    createService,
    updateService,
    deactivateService,
    activateService,
    getMasterBookings,
    createManualBooking,
    cancelBooking,
    getAvailableSlots,
    getBookingWindow,
    getMasterProfile,
    updateMasterProfile,
} = vi.hoisted(() => ({
    getMasterServices: vi.fn(),
    createService: vi.fn(),
    updateService: vi.fn(),
    deactivateService: vi.fn(),
    activateService: vi.fn(),
    getMasterBookings: vi.fn(),
    createManualBooking: vi.fn(),
    cancelBooking: vi.fn(),
    getAvailableSlots: vi.fn(),
    getBookingWindow: vi.fn(),
    getMasterProfile: vi.fn(),
    updateMasterProfile: vi.fn(),
}))

vi.mock('../services/api', () => ({
    getMasterServices,
    createService,
    updateService,
    deactivateService,
    activateService,
    getMasterBookings,
    createManualBooking,
    cancelBooking,
    getAvailableSlots,
    getBookingWindow,
    getMasterProfile,
    updateMasterProfile,
}))

import MasterDashboardView from '../views/MasterDashboardView.vue'

const mockServices = [{
        id: 1,
        name: 'Манікюр',
        description: 'Класичний манікюр',
        duration_minutes: 60,
        price: '500',
        is_active: true,
    },
    {
        id: 2,
        name: 'Педикюр',
        description: 'Догляд за стопами',
        duration_minutes: 90,
        price: '800',
        is_active: false,
    },
]

const mockBookings = [{
        id: 1,
        client_name: 'Олена Коваль',
        client_phone: '+380991234567',
        service_name: 'Манікюр',
        date: '2026-12-10',
        start_time: '10:00:00',
        status: 'CONFIRMED',
    },
    {
        id: 2,
        client_name: 'Марія Петренко',
        client_phone: '+380671234567',
        service_name: 'Педикюр',
        date: '2026-12-12',
        start_time: '12:00:00',
        status: 'CANCELLED',
    },
]

const mockProfile = {
    name: 'Анна',
    last_name: 'Коваль',
    specialization: 'Майстер манікюру',
    experience_years: 3,
    about: 'Майстер із досвідом роботи',
    photo_url: '',
}

describe('MasterDashboardView', () => {
    let wrapper

    const mountComponent = async() => {
        wrapper = mount(MasterDashboardView, {
            global: {
                stubs: {
                    MasterSchedule: true,
                },
            },
        })

        await flushPromises()
        return wrapper
    }

    beforeEach(() => {
        vi.clearAllMocks()

        getMasterServices.mockResolvedValue(mockServices)
        getMasterBookings.mockResolvedValue(mockBookings)
        getMasterProfile.mockResolvedValue(mockProfile)
        getBookingWindow.mockResolvedValue({
            min_date: '2026-12-01',
            max_date: '2026-12-31',
        })

        updateMasterProfile.mockResolvedValue(mockProfile)
        createService.mockResolvedValue({ id: 3 })
        updateService.mockResolvedValue({})
        deactivateService.mockResolvedValue({})
        activateService.mockResolvedValue({})
        createManualBooking.mockResolvedValue({})
        cancelBooking.mockResolvedValue({})
        getAvailableSlots.mockResolvedValue({ slots: ['10:00', '11:00'] })
    })

    it('відображає заголовок і вкладки панелі майстра', async() => {
        await mountComponent()

        expect(wrapper.text()).toContain('Панель майстра')
        expect(wrapper.text()).toContain('Записи')
        expect(wrapper.text()).toContain('Послуги')
        expect(wrapper.text()).toContain('Графік')
        expect(wrapper.text()).toContain('Інформація про мене')
    })

    it('завантажує записи, послуги, профіль та період бронювання', async() => {
        await mountComponent()

        expect(getMasterBookings).toHaveBeenCalledTimes(1)
        expect(getMasterServices).toHaveBeenCalledTimes(1)
        expect(getMasterProfile).toHaveBeenCalledTimes(1)
        expect(getBookingWindow).toHaveBeenCalledTimes(1)
    })

    it('відображає записи клієнтів та їхні статуси', async() => {
        await mountComponent()

        expect(wrapper.text()).toContain('Олена Коваль')
        expect(wrapper.text()).toContain('Марія Петренко')
        expect(wrapper.text()).toContain('Підтверджено')
        expect(wrapper.text()).toContain('Скасовано')
    })

    it('відкриває вкладку послуг та відображає список', async() => {
        await mountComponent()

        const servicesTab = wrapper.findAll('.sidebar-button')
            .find(button => button.text().includes('Послуги'))

        await servicesTab.trigger('click')

        expect(wrapper.text()).toContain('Мої послуги')
        expect(wrapper.text()).toContain('Манікюр')
        expect(wrapper.text()).toContain('Педикюр')
        expect(wrapper.text()).toContain('500 грн')
    })

    it('відкриває вкладку графіка', async() => {
        await mountComponent()

        const scheduleTab = wrapper.findAll('.sidebar-button')
            .find(button => button.text().includes('Графік'))

        await scheduleTab.trigger('click')

        expect(wrapper.findComponent({ name: 'MasterSchedule' }).exists()).toBe(true)
    })

    it('відображає завантажені дані профілю майстра', async() => {
        await mountComponent()

        const profileTab = wrapper.findAll('.sidebar-button')
            .find(button => button.text().includes('Інформація про мене'))

        await profileTab.trigger('click')

        expect(wrapper.find('.profile-form').exists()).toBe(true)
        expect(wrapper.find('input[placeholder="Твоє ім\'я"]').element.value).toBe('Анна')
        expect(wrapper.find('input[placeholder="Твоє прізвище"]').element.value).toBe('Коваль')
        expect(wrapper.text()).toContain('Майстер манікюру')
    })

    it('не зберігає профіль без імені та прізвища', async() => {
        getMasterProfile.mockResolvedValue({
            name: '',
            last_name: '',
            specialization: '',
            experience_years: null,
            about: '',
            photo_url: '',
        })

        await mountComponent()

        const profileTab = wrapper.findAll('.sidebar-button')
            .find(button => button.text().includes('Інформація про мене'))

        await profileTab.trigger('click')
        await wrapper.find('.profile-form').trigger('submit')
        await flushPromises()

        expect(updateMasterProfile).not.toHaveBeenCalled()
        expect(wrapper.text()).toContain("Вкажіть ім'я та прізвище майстра.")
    })

    it('зберігає змінений профіль через API', async() => {
        await mountComponent()

        const profileTab = wrapper.findAll('.sidebar-button')
            .find(button => button.text().includes('Інформація про мене'))

        await profileTab.trigger('click')

        await wrapper.find('input[placeholder="Твоє ім\'я"]').setValue('Олена')
        await wrapper.find('input[placeholder="Твоє прізвище"]').setValue('Іваненко')

        await wrapper.find('.profile-form').trigger('submit')
        await flushPromises()

        expect(updateMasterProfile).toHaveBeenCalledWith({
            name: 'Олена',
            last_name: 'Іваненко',
            specialization: 'Майстер манікюру',
            about: 'Майстер із досвідом роботи',
            experience_years: 3,
        })

        expect(wrapper.text()).toContain('Профіль успішно збережено!')
    })
})