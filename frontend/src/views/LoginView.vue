<script setup>
import { reactive, ref, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { signIn } from '../services/auth'

const router = useRouter()
const route = useRoute()
const form = reactive({ email: '', password: '' })
const errorMessage = ref('')
const isSubmitting = ref(false)
const registered = computed(() => route.query.registered === '1')

async function submitLogin() {
  if (isSubmitting.value) return
  errorMessage.value = ''
  isSubmitting.value = true
  try {
    const user = await signIn({ email: form.email, password: form.password })
    const requested = typeof route.query.redirect === 'string' ? route.query.redirect : ''
    const safeRedirect = requested.startsWith('/') && !requested.startsWith('//')
    await router.replace(safeRedirect ? requested : (user.role === 'MASTER' ? '/master' : '/my-bookings'))
  } catch (error) {
    errorMessage.value = error.message || 'Не вдалося виконати вхід.'
  } finally {
    isSubmitting.value = false
  }
}
</script>

<template>
    <section class="auth-shell">
        <div class="auth-card">

            <h1 class="auth-title">З поверненням!</h1>

            <p class="auth-description">
                Увійди до свого кабінету,
                щоб керувати своїми записами.
            </p>

            <form class="beauty-auth-form" @submit.prevent="submitLogin" @input="errorMessage = ''">
                <div class="form-floating auth-field">
                    <input id="login-email" v-model.trim="form.email" type="email" class="form-control"
                        placeholder="Електронна пошта" autocomplete="email" required />

                    <label for="login-email">
                        Електронна пошта
                    </label>
                </div>

                <div class="form-floating auth-field">
                    <input id="login-password" v-model="form.password" type="password" class="form-control"
                        placeholder="Пароль" autocomplete="current-password" required />

                    <label for="login-password">
                        Пароль
                    </label>
                </div>

                <button type="submit" class="auth-submit" :disabled="isSubmitting">
                    {{ isSubmitting ? 'Вхід...' : 'Увійти' }}
                </button>

                <p v-if="registered" class="auth-notice" role="status">
                    Реєстрація успішна. Тепер увійдіть до свого облікового запису.
                </p>
                <p v-if="errorMessage" class="auth-error" role="alert">{{ errorMessage }}</p>
            </form>

            <div class="auth-footer">
                <p>
                    Ще немає облікового запису?
                    <RouterLink to="/register" class="auth-link">
                        Зареєструватися
                    </RouterLink>
                </p>

                <RouterLink to="/" class="back-link">
                    ← На головну
                </RouterLink>
            </div>

        </div>
    </section>
</template>
