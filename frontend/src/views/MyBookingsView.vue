<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import BookingCard from '../components/BookingCard.vue'
import { cancelBooking, getMyBookings } from '../services/api'

const route = useRoute()
const bookings = ref([])
const loading = ref(true)
const error = ref('')
const feedback = ref(route.query.created === '1' ? 'Запис успішно створено!' : '')
const cancellingId = ref(null)

function displayDate(value) {
  return new Date(`${value}T12:00:00`).toLocaleDateString('uk-UA')
}

function adaptBooking(item) {
  return {
    id: item.id,
    serviceName: item.service_name,
    date: displayDate(item.date),
    rawDate: item.date,
    startTime: item.start_time?.slice(0, 5) || '',
    endTime: item.end_time?.slice(0, 5) || '',
    status: item.status,
  }
}

async function loadBookings() {
  loading.value = true
  error.value = ''
  try {
    const data = await getMyBookings()
    if (!Array.isArray(data)) throw new Error('Сервер повернув некоректний список записів.')
    bookings.value = data.map(adaptBooking)
  } catch (err) {
    error.value = err.message || 'Не вдалося завантажити записи.'
    bookings.value = []
  } finally {
    loading.value = false
  }
}

async function cancelMyBooking(booking) {
  if (cancellingId.value || booking.status !== 'CONFIRMED') return
  if (!window.confirm(`Скасувати запис на ${booking.date} о ${booking.startTime}?`)) return
  cancellingId.value = booking.id
  feedback.value = ''
  error.value = ''
  try {
    const updated = await cancelBooking(booking.id)
    bookings.value = bookings.value.map((item) => item.id === booking.id
      ? adaptBooking(updated)
      : item)
    feedback.value = 'Бронювання скасовано. Відповідний час знову доступний.'
  } catch (err) {
    error.value = err.message || 'Не вдалося скасувати бронювання.'
  } finally {
    cancellingId.value = null
  }
}

onMounted(loadBookings)
</script>

<template>
    <div class="my-bookings-page">
        <section class="bookings-hero">
            <div class="page-container">
                <h1>ОСОБИСТИЙ КАБІНЕТ</h1>
                <p>
                    Переглядай інформацію про свої візити.
                </p>
            </div>
        </section>

        <section class="bookings-section">
            <div class="page-container">

                <div class="section-heading">
                    <div>
                        <h2>Історія записів</h2>
                    </div>

                    <span class="booking-count">
                        Усього записів: {{ bookings.length }}
                    </span>
                </div>

                <p v-if="feedback" class="demo-message" role="status">{{ feedback }}</p>
                <p v-if="error" class="demo-message error" role="alert">
                    {{ error }}
                    <button type="button" class="retry-button" @click="loadBookings">Повторити</button>
                </p>
                <p v-if="loading" class="demo-message" role="status">Завантажуємо ваші записи…</p>

                <div v-if="!loading && !error && bookings.length" class="bookings-grid">
                    <div v-for="booking in bookings" :key="booking.id" class="booking-entry">
                        <BookingCard :booking="booking" />
                        <button v-if="booking.status === 'CONFIRMED'" type="button" class="cancel-button"
                            :disabled="!!cancellingId" @click="cancelMyBooking(booking)">
                            {{ cancellingId === booking.id ? 'Скасовуємо…' : 'Скасувати запис' }}
                        </button>
                    </div>
                </div>

                <div v-if="!loading && !error && bookings.length === 0" class="empty-state">
                    <div class="empty-icon">
                        <i class="fa-regular fa-calendar"></i>
                    </div>

                    <h3>Записів поки немає</h3>
                    <p>
                        Обери процедуру та заплануй
                        свій перший візит.
                    </p>
                    <RouterLink to="/services" class="primary-button">
                        Переглянути послуги
                    </RouterLink>
                </div>

                <div v-if="!loading && !error && bookings.length" class="new-booking-area">
                    <RouterLink to="/services" class="primary-button">
                        <i class="fa-solid fa-plus"></i>
                        Новий запис
                    </RouterLink>
                </div>

            </div>
        </section>
    </div>
</template>

<style scoped>
.my-bookings-page {
    color: #460233;
}

.page-container {
    width: 100%;
    max-width: 1180px;
    margin: 0 auto;
    padding: 0 20px;
}

.bookings-hero {
    padding: 75px 0;
    background: linear-gradient(135deg,
            #fefafe 0%,
            #f9e9f4 100%);
    text-align: center;
}

.section-label {
    color: #b33791;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 2px;
}

.bookings-hero h1 {
    margin: 18px 0;
    color: #460233;
    font-family: Georgia, serif;
    font-size: clamp(36px, 5vw, 52px);
}

.bookings-hero p {
    max-width: 600px;
    margin: 0 auto;
    color: #76556c;
    font-size: 16px;
    line-height: 1.8;
}

.bookings-section {
    padding: 70px 0 90px;
}

.section-heading {
    display: flex;
    justify-content: space-between;
    align-items: end;
    flex-wrap: wrap;
    gap: 16px;
    margin-bottom: 25px;
}

.section-heading h2 {
    margin: 12px 0 0;
    color: #460233;
    font-family: Georgia, serif;
    font-size: 34px;
}

.booking-count {
    color: #987d90;
    font-size: 14px;
}

.demo-message {
    margin: 0 0 28px;
    padding: 15px 18px;
    border-radius: 12px;
    background: #f9eef6;
    color: #76556c;
    font-size: 13px;
    line-height: 1.7;
}

.demo-message i {
    margin-right: 8px;
    color: #b33791;
}

.bookings-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    align-items: start;
    gap: 24px;
}

/* Кнопка нового запису */
.new-booking-area {
    display: flex;
    justify-content: center;
    margin-top: 38px;
}

.primary-button {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
    padding: 14px 28px;
    border-radius: 30px;
    background: #b33791;
    color: white;
    text-decoration: none;
    font-weight: 600;
}

.primary-button:hover {
    background: #962878;
    color: white;
}

/* Порожній список */
.empty-state {
    padding: 65px 20px;
    border: 1px solid #f7e1f7;
    border-radius: 20px;
    background: white;
    text-align: center;
}

.empty-icon {
    display: flex;
    justify-content: center;
    align-items: center;
    width: 80px;
    height: 80px;
    margin: 0 auto 22px;
    border-radius: 50%;
    background: #f9e9f4;
    color: #b33791;
    font-size: 30px;
}

.empty-state h3 {
    color: #460233;
    font-size: 24px;
}

.empty-state p {
    margin: 15px 0 25px;
    color: #76556c;
}

@media (max-width: 768px) {
    .bookings-grid {
        grid-template-columns: 1fr;
    }

    .bookings-hero {
        padding: 55px 0;
    }

    .bookings-section {
        padding: 45px 0 65px;
    }

    .section-heading h2 {
        font-size: 29px;
    }
}

.booking-entry {
    display: flex;
    flex-direction: column;
    gap: 10px;
}
.cancel-button {
    padding: 12px 18px;
    border: 1px solid #bc497c;
    border-radius: 24px;
    background: white;
    color: #97365d;
    cursor: pointer;
    align-self: flex-end;
    font-weight: 600;
}
.cancel-button:hover:not(:disabled) { background: #fff0f6; }
.cancel-button:disabled { opacity: 0.55; cursor: wait; }
.demo-message.error { background: #fff0f4; color: #9c234e; }
.retry-button {
    margin-left: 8px;
    border: 1px solid currentColor;
    border-radius: 10px;
    background: white;
    padding: 5px 10px;
    cursor: pointer;
}
</style>