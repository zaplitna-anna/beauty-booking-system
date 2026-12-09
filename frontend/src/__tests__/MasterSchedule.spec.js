import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'

const {
    getWeeklySchedule,
    saveWeeklyScheduleDay,
    getMasterSchedule,
    saveDateWorkHours,
    setDateDayOff,
    resetDateSchedule,
} = vi.hoisted(() => ({
    getWeeklySchedule: vi.fn(),
    saveWeeklyScheduleDay: vi.fn(),
    getMasterSchedule: vi.fn(),
    saveDateWorkHours: vi.fn(),
    setDateDayOff: vi.fn(),
    resetDateSchedule: vi.fn(),
}))

vi.mock('../services/api', () => ({
    getWeeklySchedule,
    saveWeeklyScheduleDay,
    getMasterSchedule,
    saveDateWorkHours,
    setDateDayOff,
    resetDateSchedule,
}))

import MasterSchedule from '../components/MasterSchedule.vue'

const weeklyData = Array.from({ length: 7 }, (_, index) => ({
    weekday_name: [
        'Понеділок',
        'Вівторок',
        'Середа',
        'Четвер',
        "П'ятниця",
        'Субота',
        'Неділя',
    ][index],
    is_configured: index === 0,
    intervals: index === 0 ?
        [{ start_time: '09:00:00', end_time: '18:00:00' }] :
        [],
}))

describe('MasterSchedule', () => {
    let wrapper

    const mountComponent = async() => {
        wrapper = mount(MasterSchedule)
        await flushPromises()
        await flushPromises()
        return wrapper
    }

    beforeEach(() => {
        vi.clearAllMocks()

        getWeeklySchedule.mockResolvedValue(weeklyData)

        getMasterSchedule.mockResolvedValue({
            source: 'weekly',
            is_day_off: false,
            intervals: [
                { start_time: '09:00:00', end_time: '18:00:00' },
            ],
        })

        saveWeeklyScheduleDay.mockResolvedValue({})
        saveDateWorkHours.mockResolvedValue({})
        setDateDayOff.mockResolvedValue({})
        resetDateSchedule.mockResolvedValue({})
    })

    it('відображає заголовок і розділи графіка', async() => {
        await mountComponent()

        expect(wrapper.text()).toContain('Мій графік')
        expect(wrapper.text()).toContain('Звичайний тижневий графік')
        expect(wrapper.text()).toContain('Налаштувати конкретну дату')
    })

    it('завантажує тижневий графік і графік обраної дати', async() => {
        await mountComponent()

        expect(getWeeklySchedule).toHaveBeenCalledTimes(1)
        expect(getMasterSchedule).toHaveBeenCalledTimes(1)
    })

    it('відображає всі сім днів тижня', async() => {
        await mountComponent()

        expect(wrapper.findAll('.weekly-row')).toHaveLength(7)
        expect(wrapper.text()).toContain('Понеділок')
        expect(wrapper.text()).toContain('Неділя')
    })

    it('відображає робочі години налаштованого дня', async() => {
        await mountComponent()

        expect(wrapper.text()).toContain('09:00–18:00')
        expect(wrapper.text()).toContain('Не налаштовано')
    })

    it('відкриває редагування тижневого графіка', async() => {
        await mountComponent()

        await wrapper.find('.weekly-row .outline-button').trigger('click')

        expect(wrapper.findAll('.weekly-row input[type="time"]')).toHaveLength(2)
        expect(wrapper.text()).toContain('Додати інтервал')
        expect(wrapper.text()).toContain('Зберегти день')
    })

    it('дозволяє додати інтервал до тижневого графіка', async() => {
        await mountComponent()

        await wrapper.find('.weekly-row .outline-button').trigger('click')

        const addButton = wrapper.findAll('.weekly-row button')
            .find(button => button.text().includes('Додати інтервал'))

        await addButton.trigger('click')

        expect(wrapper.findAll('.weekly-row input[type="time"]')).toHaveLength(4)
    })

    it('зберігає тижневий графік із правильними годинами', async() => {
        await mountComponent()

        await wrapper.find('.weekly-row .outline-button').trigger('click')

        const inputs = wrapper.findAll('.weekly-row input[type="time"]')
        await inputs[0].setValue('08:00')
        await inputs[1].setValue('17:00')

        await wrapper.findAll('.weekly-row button')
            .find(button => button.text().includes('Зберегти день'))
            .trigger('click')

        await flushPromises()

        expect(saveWeeklyScheduleDay).toHaveBeenCalledWith(0, [
            { start_time: '08:00', end_time: '17:00' },
        ])
        expect(wrapper.text()).toContain('Тижневий графік збережено.')
    })

    it('не дозволяє зберегти інтервали, що перетинаються', async() => {
        await mountComponent()

        const addButton = wrapper.find('.intervals-section .outline-button')
        await addButton.trigger('click')

        const inputs = wrapper.findAll('.intervals-section input[type="time"]')

        await inputs[0].setValue('09:00')
        await inputs[1].setValue('12:00')
        await inputs[2].setValue('11:00')
        await inputs[3].setValue('14:00')

        await wrapper.find('.save-button').trigger('click')

        expect(saveDateWorkHours).not.toHaveBeenCalled()
        expect(wrapper.find('[role="alert"]').text()).toContain(
            'Перевірте години: інтервали не повинні перетинатися.'
        )
    })

    it('зберігає робочі години для конкретної дати', async() => {
        await mountComponent()

        const inputs = wrapper.findAll('.intervals-section input[type="time"]')

        await inputs[0].setValue('10:00')
        await inputs[1].setValue('16:00')

        await wrapper.find('.save-button').trigger('click')
        await flushPromises()

        expect(saveDateWorkHours).toHaveBeenCalledWith(
            expect.any(String), [{ start_time: '10:00', end_time: '16:00' }]
        )

        expect(wrapper.text()).toContain('Графік успішно збережено!')
    })

    it('дозволяє позначити конкретну дату вихідним', async() => {
        await mountComponent()

        await wrapper.find('.day-off-option input').setValue(true)
        await wrapper.find('.save-button').trigger('click')
        await flushPromises()

        expect(setDateDayOff).toHaveBeenCalledWith(expect.any(String))
        expect(saveDateWorkHours).not.toHaveBeenCalled()
    })

    it('не дозволяє зберегти робочий день без інтервалів', async() => {
        await mountComponent()

        await wrapper.findAll('.intervals-section .remove-button')[0].trigger('click')
        await wrapper.find('.save-button').trigger('click')

        expect(saveDateWorkHours).not.toHaveBeenCalled()
        expect(wrapper.find('[role="alert"]').text()).toContain(
            'Додайте інтервал або позначте день вихідним.'
        )
    })

    it('відновлює звичайний графік для дати з індивідуальними змінами', async() => {
        getMasterSchedule.mockResolvedValue({
            source: 'date',
            is_day_off: false,
            intervals: [
                { start_time: '10:00:00', end_time: '16:00:00' },
            ],
        })

        await mountComponent()

        const resetButton = wrapper.findAll('.schedule-actions .outline-button')
            .find(button => button.text().includes('Відновити звичайний графік'))

        expect(resetButton).toBeTruthy()

        await resetButton.trigger('click')
        await flushPromises()

        expect(resetDateSchedule).toHaveBeenCalledWith(expect.any(String))
        expect(wrapper.text()).toContain(
            'Відновлено тижневий графік для цієї дати.'
        )
    })

    it('показує помилку, якщо сервер не завантажив тижневий графік', async() => {
        getWeeklySchedule.mockRejectedValue(new Error('Помилка завантаження'))

        await mountComponent()

        expect(wrapper.find('[role="alert"]').text()).toContain(
            'Помилка завантаження'
        )
    })

    it('показує помилку, якщо сервер не зберіг графік', async() => {
        saveDateWorkHours.mockRejectedValue(new Error('Помилка збереження'))

        await mountComponent()

        await wrapper.find('.save-button').trigger('click')
        await flushPromises()

        expect(wrapper.find('[role="alert"]').text()).toContain(
            'Помилка збереження'
        )
    })
})