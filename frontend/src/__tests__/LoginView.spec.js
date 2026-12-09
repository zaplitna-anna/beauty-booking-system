import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'

const { signIn, replace, route } = vi.hoisted(() => ({
    signIn: vi.fn(),
    replace: vi.fn(),
    route: { query: {} },
}))

vi.mock('../services/auth', () => ({
    signIn,
}))

vi.mock('vue-router', () => ({
    useRouter: () => ({ replace }),
    useRoute: () => route,
}))

import LoginView from '../views/LoginView.vue'

describe('LoginView', () => {
    let wrapper

    beforeEach(() => {
        vi.clearAllMocks()
        route.query = {}
        signIn.mockResolvedValue({ role: 'CLIENT' })

        wrapper = mount(LoginView, {
            global: {
                stubs: {
                    RouterLink: {
                        template: '<a><slot /></a>',
                    },
                },
            },
        })
    })

    it('відображає поля електронної пошти та пароля', () => {
        expect(wrapper.find('#login-email').exists()).toBe(true)
        expect(wrapper.find('#login-password').exists()).toBe(true)
    })

    it('встановлює правильні типи та обов’язковість полів', () => {
        expect(wrapper.find('#login-email').attributes('type')).toBe('email')
        expect(wrapper.find('#login-password').attributes('type')).toBe('password')
        expect(wrapper.find('#login-email').attributes('required')).toBeDefined()
        expect(wrapper.find('#login-password').attributes('required')).toBeDefined()
    })

    it('показує повідомлення про успішну реєстрацію', async() => {
        route.query = { registered: '1' }

        wrapper.unmount()
        wrapper = mount(LoginView, {
            global: {
                stubs: {
                    RouterLink: {
                        template: '<a><slot /></a>',
                    },
                },
            },
        })

        expect(wrapper.text()).toContain(
            'Реєстрація успішна. Тепер увійдіть до свого облікового запису.'
        )
    })

    it('викликає signIn з введеними даними', async() => {
        await wrapper.find('#login-email').setValue('anna@example.com')
        await wrapper.find('#login-password').setValue('password123')

        await wrapper.find('form').trigger('submit')
        await flushPromises()

        expect(signIn).toHaveBeenCalledWith({
            email: 'anna@example.com',
            password: 'password123',
        })
    })

    it('перенаправляє клієнта до його записів', async() => {
        signIn.mockResolvedValue({ role: 'CLIENT' })

        await wrapper.find('#login-email').setValue('anna@example.com')
        await wrapper.find('#login-password').setValue('password123')
        await wrapper.find('form').trigger('submit')
        await flushPromises()

        expect(replace).toHaveBeenCalledWith('/my-bookings')
    })

    it('перенаправляє майстра до панелі керування', async() => {
        signIn.mockResolvedValue({ role: 'MASTER' })

        await wrapper.find('#login-email').setValue('master@example.com')
        await wrapper.find('#login-password').setValue('password123')
        await wrapper.find('form').trigger('submit')
        await flushPromises()

        expect(replace).toHaveBeenCalledWith('/master')
    })

    it('використовує безпечну адресу перенаправлення', async() => {
        route.query = { redirect: '/services' }

        wrapper.unmount()
        wrapper = mount(LoginView, {
            global: {
                stubs: {
                    RouterLink: {
                        template: '<a><slot /></a>',
                    },
                },
            },
        })

        await wrapper.find('#login-email').setValue('anna@example.com')
        await wrapper.find('#login-password').setValue('password123')
        await wrapper.find('form').trigger('submit')
        await flushPromises()

        expect(replace).toHaveBeenCalledWith('/services')
    })

    it('не використовує небезпечну адресу перенаправлення', async() => {
        route.query = { redirect: '//example.com' }

        wrapper.unmount()
        wrapper = mount(LoginView, {
            global: {
                stubs: {
                    RouterLink: {
                        template: '<a><slot /></a>',
                    },
                },
            },
        })

        await wrapper.find('#login-email').setValue('anna@example.com')
        await wrapper.find('#login-password').setValue('password123')
        await wrapper.find('form').trigger('submit')
        await flushPromises()

        expect(replace).toHaveBeenCalledWith('/my-bookings')
    })

    it('показує повідомлення про помилку входу', async() => {
        signIn.mockRejectedValue(new Error('Неправильний пароль'))

        await wrapper.find('#login-email').setValue('anna@example.com')
        await wrapper.find('#login-password').setValue('wrongpassword')
        await wrapper.find('form').trigger('submit')
        await flushPromises()

        expect(wrapper.find('[role="alert"]').text()).toBe('Неправильний пароль')
        expect(replace).not.toHaveBeenCalled()
    })

    it('очищає повідомлення про помилку після введення даних', async() => {
        signIn.mockRejectedValue(new Error('Помилка входу'))

        await wrapper.find('#login-email').setValue('anna@example.com')
        await wrapper.find('#login-password').setValue('wrongpassword')
        await wrapper.find('form').trigger('submit')
        await flushPromises()

        expect(wrapper.find('[role="alert"]').exists()).toBe(true)

        await wrapper.find('#login-email').setValue('new@example.com')

        expect(wrapper.find('[role="alert"]').exists()).toBe(false)
    })
})