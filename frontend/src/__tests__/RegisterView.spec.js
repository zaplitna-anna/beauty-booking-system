import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'

const { registerClient, replace } = vi.hoisted(() => ({
    registerClient: vi.fn(),
    replace: vi.fn(),
}))

vi.mock('../services/api', () => ({
    registerClient,
}))

vi.mock('vue-router', () => ({
    useRouter: () => ({
        replace,
    }),
}))

import RegisterView from '../views/RegisterView.vue'

describe('RegisterView', () => {
    let wrapper

    beforeEach(() => {
        vi.clearAllMocks()
        registerClient.mockResolvedValue({})
        wrapper = mount(RegisterView, {
            global: {
                stubs: {
                    RouterLink: {
                        template: '<a><slot /></a>',
                    },
                },
            },
        })
    })

    it('відображає всі поля реєстрації', () => {
        expect(wrapper.find('#register-name').exists()).toBe(true)
        expect(wrapper.find('#register-last-name').exists()).toBe(true)
        expect(wrapper.find('#register-phone').exists()).toBe(true)
        expect(wrapper.find('#register-email').exists()).toBe(true)
        expect(wrapper.find('#register-password').exists()).toBe(true)
        expect(wrapper.find('#register-confirm-password').exists()).toBe(true)
    })

    it('встановлює правильні типи полів', () => {
        expect(wrapper.find('#register-email').attributes('type')).toBe('email')
        expect(wrapper.find('#register-phone').attributes('type')).toBe('tel')
        expect(wrapper.find('#register-password').attributes('type')).toBe('password')
    })

    it('позначає обов’язкові поля', () => {
        const fields = wrapper.findAll('.beauty-auth-form input')

        fields.forEach(field => {
            expect(field.attributes('required')).toBeDefined()
        })
    })

    it('встановлює мінімальну довжину пароля 8 символів', () => {
        expect(wrapper.find('#register-password').attributes('minlength')).toBe('8')
        expect(wrapper.find('#register-confirm-password').attributes('minlength')).toBe('8')
    })

    it('форматує номер телефону під час введення', async() => {
        const phone = wrapper.find('#register-phone')

        await phone.setValue('0991234567')

        expect(phone.element.value).toBe('+380 (99) 123-45-67')
    })

    it('показує помилку, якщо паролі не збігаються', async() => {
        await wrapper.find('#register-password').setValue('password123')
        await wrapper.find('#register-confirm-password').setValue('different123')

        await wrapper.find('form').trigger('submit')
        await flushPromises()

        expect(wrapper.text()).toContain('Паролі не збігаються.')
        expect(registerClient).not.toHaveBeenCalled()
    })

    it('показує помилку, якщо номер телефону некоректний', async() => {
        await wrapper.find('#register-password').setValue('password123')
        await wrapper.find('#register-confirm-password').setValue('password123')
        await wrapper.find('#register-phone').setValue('123')

        await wrapper.find('form').trigger('submit')
        await flushPromises()

        expect(wrapper.text()).toContain('Введіть номер телефону у форматі')
        expect(registerClient).not.toHaveBeenCalled()
    })

    it('викликає реєстрацію та перенаправляє на сторінку входу', async() => {
        await wrapper.find('#register-name').setValue('Анна')
        await wrapper.find('#register-last-name').setValue('Іваненко')
        await wrapper.find('#register-phone').setValue('0991234567')
        await wrapper.find('#register-email').setValue('anna@example.com')
        await wrapper.find('#register-password').setValue('password123')
        await wrapper.find('#register-confirm-password').setValue('password123')

        await wrapper.find('form').trigger('submit')
        await flushPromises()

        expect(registerClient).toHaveBeenCalledWith({
            name: 'Анна',
            last_name: 'Іваненко',
            phone: '+380991234567',
            email: 'anna@example.com',
            password: 'password123',
        })

        expect(replace).toHaveBeenCalledWith({
            name: 'login',
            query: { registered: '1' },
        })
    })

    it('показує повідомлення, якщо сервер повернув помилку', async() => {
        registerClient.mockRejectedValue(new Error('Помилка сервера'))

        await wrapper.find('#register-name').setValue('Анна')
        await wrapper.find('#register-last-name').setValue('Іваненко')
        await wrapper.find('#register-phone').setValue('0991234567')
        await wrapper.find('#register-email').setValue('anna@example.com')
        await wrapper.find('#register-password').setValue('password123')
        await wrapper.find('#register-confirm-password').setValue('password123')

        await wrapper.find('form').trigger('submit')
        await flushPromises()

        expect(wrapper.text()).toContain('Помилка сервера')
        expect(replace).not.toHaveBeenCalled()
    })
})