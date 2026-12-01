<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  createBooking, getAvailableSlots, getBookingWindow, getServices,
} from '../services/api'
import { loadCurrentUser, clearAuth } from '../services/auth'

const route = useRoute()
const router = useRouter()
const services = ref([])
const bookingWindow = ref(null)
const loadingInitial = ref(true)
const pageError = ref('')
const selectedServiceId = ref(typeof route.query.service === 'string' ? route.query.service : '')
const selectedDate = ref(typeof route.query.date === 'string' ? route.query.date : '')
const selectedTime = ref('')
const initialTime = ref(typeof route.query.time === 'string' ? route.query.time : '')
const availableSlots = ref([])
const loadingSlots = ref(false)
const slotsError = ref('')
const submitting = ref(false)
const bookingError = ref('')
let latestSlotsRequest = 0

const selectedService = computed(() => services.value.find(
  (service) => String(service.id) === selectedServiceId.value
))
const minDate = computed(() => bookingWindow.value?.min_date || '')
const maxDate = computed(() => bookingWindow.value?.max_date || '')
const validDate = computed(() => Boolean(
  selectedDate.value && bookingWindow.value &&
  selectedDate.value >= minDate.value && selectedDate.value <= maxDate.value
))
const canSubmit = computed(() => Boolean(
  selectedService.value && validDate.value &&
  availableSlots.value.includes(selectedTime.value) &&
  !loadingInitial.value && !loadingSlots.value && !submitting.value
))
const formattedDate = computed(() => selectedDate.value
  ? new Date(`${selectedDate.value}T12:00:00`).toLocaleDateString('uk-UA')
  : 'Не обрано'
)
const formatPrice = (value) =>
  `${Number(value).toLocaleString('uk-UA', { maximumFractionDigits: 2 })} грн`

async function loadInitialData() {
  loadingInitial.value = true
  pageError.value = ''
  try {
    const [list, window] = await Promise.all([getServices(), getBookingWindow()])
    if (!Array.isArray(list) || !window?.min_date || !window?.max_date) {
      throw new Error('Сервер повернув некоректні дані для запису.')
    }
    services.value = list
    bookingWindow.value = window
    if (!list.some((service) => String(service.id) === selectedServiceId.value)) {
      selectedServiceId.value = ''
      initialTime.value = ''
    }
    if (selectedDate.value && !validDate.value) {
      selectedDate.value = ''
      initialTime.value = ''
    }
  } catch (error) {
    services.value = []
    bookingWindow.value = null
    pageError.value = error.message || 'Не вдалося завантажити дані для запису.'
  } finally {
    loadingInitial.value = false
  }
}

watch([selectedServiceId, selectedDate, minDate, maxDate], async () => {
  const requestId = ++latestSlotsRequest
  selectedTime.value = ''
  availableSlots.value = []
  slotsError.value = ''
  bookingError.value = ''
  loadingSlots.value = false

  if (!selectedService.value || !selectedDate.value || !bookingWindow.value) return
  if (!validDate.value) {
    slotsError.value = `Оберіть дату від ${minDate.value} до ${maxDate.value}.`
    initialTime.value = ''
    return
  }

  loadingSlots.value = true
  try {
    const data = await getAvailableSlots({ service: selectedServiceId.value, date: selectedDate.value })
    if (requestId !== latestSlotsRequest) return
    if (!Array.isArray(data?.slots)) throw new Error('Сервер не повернув список годин.')
    availableSlots.value = data.slots
    if (initialTime.value && data.slots.includes(initialTime.value)) {
      selectedTime.value = initialTime.value
    }
    initialTime.value = ''
  } catch (error) {
    if (requestId !== latestSlotsRequest) return
    slotsError.value = error.message || 'Не вдалося отримати доступні години.'
  } finally {
    if (requestId === latestSlotsRequest) loadingSlots.value = false
  }
})

watch(() => route.query.service, (value) => {
  const newId = typeof value === 'string' ? value : ''
  if (newId !== selectedServiceId.value) selectedServiceId.value = newId
})

async function reloadSlots() {
  const requestId = ++latestSlotsRequest
  selectedTime.value = ''
  availableSlots.value = []
  slotsError.value = ''
  if (!selectedService.value || !validDate.value) return
  loadingSlots.value = true
  try {
    const data = await getAvailableSlots({ service: selectedServiceId.value, date: selectedDate.value })
    if (requestId !== latestSlotsRequest) return
    if (!Array.isArray(data?.slots)) throw new Error('Сервер не повернув список годин.')
    availableSlots.value = data.slots
  } catch (error) {
    if (requestId === latestSlotsRequest) slotsError.value = error.message || 'Не вдалося оновити години.'
  } finally {
    if (requestId === latestSlotsRequest) loadingSlots.value = false
  }
}

function loginRedirect() {
  const redirect = router.resolve({
    name: 'booking',
    query: { service: selectedServiceId.value, date: selectedDate.value, time: selectedTime.value },
  }).fullPath
  return router.push({ name: 'login', query: { redirect } })
}

async function submitBooking() {
  if (!canSubmit.value) return
  bookingError.value = ''
  submitting.value = true
  try {
    const user = await loadCurrentUser()
    if (!user) {
      await loginRedirect()
      return
    }
    if (user.role !== 'CLIENT') {
      bookingError.value = 'Онлайн-запис доступний лише клієнтам. Увійдіть як клієнт.'
      return
    }
    await createBooking({
      service: selectedServiceId.value,
      date: selectedDate.value,
      start_time: selectedTime.value,
    })
    await router.push({ name: 'my-bookings', query: { created: '1' } })
  } catch (error) {
    if (error.status === 401) {
      clearAuth()
      await loginRedirect()
      return
    }
    bookingError.value = error.message || 'Не вдалося створити запис.'
    if (error.status === 400 || error.status === 404) await reloadSlots()
  } finally {
    submitting.value = false
  }
}

onMounted(loadInitialData)
</script>

<template>
    <div class="booking-page">
        <section class="booking-hero">
            <div class="page-container">
                <h1>Запис на процедуру</h1>
                <p>
                    Обери послугу та зручний час
                    для свого візиту до майстра.
                </p>
            </div>
        </section>
        <section class="booking-section">
            <div class="page-container">
                <div class="booking-layout">
                    <form class="booking-form" @submit.prevent="submitBooking">
                        <h2>Деталі запису</h2>
                        <p v-if="loadingInitial" class="field-hint" role="status">Завантажуємо послуги та календар…</p>
                        <p v-else-if="pageError" class="booking-notice error" role="alert">
                            {{ pageError }}
                            <button type="button" class="retry-button" @click="loadInitialData">Повторити</button>
                        </p>
                        <p v-else-if="services.length === 0" class="field-hint">
                            Майстер поки не додав послуг. Запис стане доступний після налаштування.
                        </p>
                        <div class="form-group">
                            <label for="booking-service">
                                <span class="step-number">01</span>
                                Обери послугу
                            </label>

                            <select id="booking-service" v-model="selectedServiceId" required :disabled="loadingInitial || !!pageError || services.length === 0">
                                <option value="" disabled>
                                    Оберіть послугу
                                </option>

                                <option v-for="service in services" :key="service.id" :value="String(service.id)">
                                    {{ service.name }} — {{ service.price }} грн
                                </option>
                            </select>
                        </div>

                        <div class="form-group">
                            <label for="booking-date">
                                <span class="step-number">02</span>
                                Обери дату
                            </label>

                            <input id="booking-date" v-model="selectedDate" type="date" :min="minDate" :max="maxDate"
                                :disabled="!selectedService || loadingInitial || !!pageError" required />

                            <p class="field-hint">
                                Доступний запис з {{ minDate || '—' }} до {{ maxDate || '—' }} включно.
                            </p>
                        </div>

                        <fieldset class="time-fieldset">
                            <legend>
                                <span class="step-number">03</span>
                                Обери час
                            </legend>

                            <p class="field-hint">
                                Години показані за реальним графіком майстра та поточними бронюваннями.
                            </p>

                            <p v-if="loadingSlots" class="field-hint" role="status">Шукаємо вільні години…</p>
                            <p v-else-if="slotsError" class="booking-notice error" role="alert">
                                {{ slotsError }}
                                <button type="button" class="retry-button" @click="reloadSlots">Повторити</button>
                            </p>
                            <p v-else-if="validDate && selectedService && availableSlots.length === 0" class="field-hint">
                                На цю дату вільного часу немає. Спробуйте інший день.
                            </p>
                            <div class="time-grid">
                                <button v-for="time in availableSlots" :key="time" type="button" class="time-button"
                                    :class="{ active: selectedTime === time }" :aria-pressed="selectedTime === time"
                                    :disabled="loadingSlots || submitting"
                                    @click="selectedTime = time; bookingError = ''">
                                    {{ time }}
                                </button>
                            </div>
                        </fieldset>

                        <button type="submit" class="submit-button" :disabled="!canSubmit">
                            {{ submitting ? 'Створюємо запис…' : 'Підтвердити запис' }}
                            <i class="fa-solid fa-arrow-right"></i>
                        </button>

                        <p v-if="bookingError" class="booking-notice error" role="alert">{{ bookingError }}</p>
                    </form>

                    <aside class="booking-summary">
                        <h2>Ваш запис</h2>
                        <div class="summary-divider"></div>
                        <div class="summary-item">
                            <span>Послуга</span>
                            <strong>
                                {{ selectedService?.name || 'Не обрано' }}
                            </strong>
                        </div>

                        <div class="summary-item">
                            <span>Дата</span>
                            <strong>{{ formattedDate }}</strong>
                        </div>

                        <div class="summary-item">
                            <span>Час</span>
                            <strong>{{ selectedTime || 'Не обрано' }}</strong>
                        </div>

                        <div class="summary-item">
                            <span>Тривалість</span>
                            <strong>
                                {{
                                    selectedService
                                        ? `${selectedService.duration_minutes} хв`
                                        : '—'
                                }}
                            </strong>
                        </div>

                        <div class="summary-divider"></div>

                        <div class="summary-total">
                            <span>Вартість</span>

                            <strong>
                                {{
                                    selectedService
                                        ? formatPrice(selectedService.price)
                                        : '—'
                                }}
                            </strong>
                        </div>

                        <p class="summary-note">
                            <i class="fa-solid fa-circle-info"></i>
                            Для підтвердження запису потрібен вхід клієнта.
                            Після підтвердження бронювання збережеться в системі.
                        </p>
                    </aside>
                </div>
            </div>
        </section>
    </div>
</template>

<style scoped>
.booking-page {
    color: var(--dark-color);
}

.page-container {
    max-width: 1180px;
    margin: 0 auto;
    padding: 0 20px;
}

.booking-hero {
    padding: 70px 0;
    background: linear-gradient(135deg,
            #fefafe 0%,
            #f9e9f4 100%);
    text-align: center;
}

.section-label {
    color: var(--main-color);
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 2px;
}

.booking-hero h1 {
    margin: 18px 0;
    color: var(--dark-color);
    font-family: Georgia, serif;
    font-size: clamp(34px, 5vw, 52px);
}

.booking-hero p {
    color: #76556c;
    font-size: 17px;
}

.booking-section {
    padding: 70px 0 90px;
}

.booking-layout {
    display: grid;
    grid-template-columns: minmax(0, 1.3fr) minmax(0, 0.85fr);
    align-items: start;
    gap: 30px;
}

.booking-form,
.booking-summary {
    padding: 35px;
    background: white;
    border: 1px solid var(--border-color);
    border-radius: 20px;
    box-shadow: 0 6px 20px rgba(179, 55, 145, 0.07);
}

.booking-form h2,
.booking-summary h2 {
    margin: 0 0 30px;
    color: var(--dark-color);
    font-family: Georgia, serif;
    font-size: 27px;
}

.form-group {
    margin-bottom: 30px;
}

.form-group label,
.time-fieldset legend {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 15px;
    color: var(--dark-color);
    font-weight: 600;
    font-size: 16px;
}

.step-number {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex: 0 0 34px;
    height: 34px;
    background: #f9e9f4;
    color: var(--main-color);
    border-radius: 50%;
    font-size: 13px;
}

.form-group select,
.form-group input {
    display: block;
    width: 100%;
    min-height: 48px;
    padding: 12px 15px;
    border: 1px solid #e5cddb;
    border-radius: 10px;
    background: white;
    color: var(--dark-color);
    font-size: 15px;
}

.form-group select:focus,
.form-group input:focus {
    outline: 2px solid rgba(179, 55, 145, 0.25);
    border-color: var(--main-color);
}

.field-hint {
    margin: 10px 0 0;
    color: #987d90;
    font-size: 13px;
    line-height: 1.6;
}

.time-fieldset {
    min-width: 0;
    margin: 0 0 30px;
    padding: 0;
    border: none;
}

.time-fieldset legend {
    width: 100%;
    float: none;
}

.time-fieldset .field-hint {
    margin-bottom: 18px;
}

.time-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 12px;
}

.time-button {
    padding: 12px;
    background: white;
    border: 1px solid var(--main-color);
    border-radius: 10px;
    color: var(--main-color);
    font-weight: 600;
    cursor: pointer;
}

.time-button:hover:not(:disabled),
.time-button.active {
    background: var(--main-color);
    color: white;
}

.time-button:disabled {
    opacity: 0.4;
    cursor: not-allowed;
}

.submit-button {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 12px;
    width: 100%;
    padding: 15px;
    border: none;
    border-radius: 30px;
    background: var(--main-color);
    color: white;
    font-weight: 600;
    cursor: pointer;
}

.submit-button:hover:not(:disabled) {
    background: #962878;
}

.submit-button:disabled {
    opacity: 0.5;
    cursor: not-allowed;
}

.booking-notice {
    margin-top: 18px;
    padding: 15px;
    background: #f9eef6;
    border-radius: 10px;
    color: #87385f;
    font-size: 14px;
}

.summary-subtitle {
    color: var(--main-color);
    font-size: 14px;
}

.summary-subtitle i {
    margin-right: 7px;
}

.summary-divider {
    height: 1px;
    margin: 25px 0;
    background: var(--border-color);
}

.summary-item {
    display: flex;
    justify-content: space-between;
    gap: 15px;
    margin-bottom: 20px;
    font-size: 14px;
}

.summary-item span {
    color: #987d90;
}

.summary-item strong {
    color: var(--dark-color);
    text-align: right;
}

.summary-total {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
}

.summary-total span {
    color: var(--dark-color);
    font-weight: 600;
}

.summary-total strong {
    color: var(--main-color);
    font-size: 26px;
}

.summary-note {
    margin: 30px 0 0;
    padding: 15px;
    background: #f9eef6;
    border-radius: 10px;
    color: #76556c;
    font-size: 13px;
    line-height: 1.7;
}

.summary-note i {
    color: var(--main-color);
    margin-right: 5px;
}

@media (max-width: 900px) {
    .booking-layout {
        grid-template-columns: 1fr;
    }
}

@media (max-width: 576px) {
    .booking-hero {
        padding: 55px 0;
    }

    .booking-section {
        padding: 40px 0 60px;
    }

    .booking-form,
    .booking-summary {
        padding: 24px;
    }

    .time-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}

.booking-notice.error {
    color: #9c234e;
    background: #fff0f4;
    border: 1px solid #f2bccf;
}
.retry-button {
    display: inline-flex;
    margin-left: 12px;
    border: 1px solid currentColor;
    border-radius: 10px;
    padding: 4px 10px;
    background: white;
    color: inherit;
    cursor: pointer;
}
</style>
