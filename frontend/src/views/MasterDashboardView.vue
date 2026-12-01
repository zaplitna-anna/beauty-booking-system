

<script setup>
import { ref, computed } from 'vue'
import MasterSchedule from '../components/MasterSchedule.vue'

const tabs = [
  { id: 'bookings', title: 'Записи', icon: 'fa-solid fa-clipboard-list' },
  { id: 'services', title: 'Послуги', icon: 'fa-solid fa-briefcase' },
  { id: 'schedule', title: 'Графік', icon: 'fa-solid fa-calendar-days' },
  { id: 'profile', title: 'Інформація про мене', icon: 'fa-solid fa-user' },
]

const activeTab = ref('bookings')
const bookings = ref([])
const services = ref([])
const profile = ref({ name: '', last_name: '', specialization: '', experience_years: null, about: '' })
const photoPreview = ref('')
const photoEditorOpen = ref(false)
const photoSource = ref('')
const photoScale = ref(1)
const photoOffsetX = ref(0)
const photoOffsetY = ref(0)
const photoImage = ref(null)
const cropDragging = ref(false)
const cropDragStart = ref({ x: 0, y: 0, offsetX: 0, offsetY: 0 })
const notice = ref('')
const noticeType = ref('success')
const showBookingForm = ref(false)
const showServiceForm = ref(false)
const editingServiceId = ref(null)
const bookingForm = ref({ customer_name: '', customer_phone: '', service: '', date: '', start_time: '' })
const serviceForm = ref({ name: '', description: '', duration: 60, price: '' })
const availableSlots = ref([])
const savedProfile = ref(false)

const confirmedCount = computed(() => bookings.value.filter(item => item.status === 'CONFIRMED').length)
const activeServices = computed(() => services.value.filter(item => item.is_active !== false))

const specializationOptions = [
  'Майстер манікюру',
  'Майстер педикюру',
  'Nail-дизайн',
  'Бровіст',
  'Лешмейкер',
  'Візажист',
  'Перукар',
  'Колорист',
  'Косметолог',
  'Майстер депіляції',
  'Масажист',
  'Майстер нарощування вій',
  'Майстер зачісок',
  'Інше',
]

const selectedSpecializations = ref([])
const showSpecializationDropdown = ref(false)

function toggleSpecialization(value) {
  const index = selectedSpecializations.value.indexOf(value)

  if (index === -1) {
    selectedSpecializations.value.push(value)
  } else {
    selectedSpecializations.value.splice(index, 1)
  }

  profile.value.specialization = selectedSpecializations.value.join(', ')
}


function showNotice(message, type = 'success') {
  notice.value = message
  noticeType.value = type
}


function choosePhoto(event) {
  const file = event.target.files?.[0]
  if (!file) return

  if (!file.type.startsWith('image/')) {
    showNotice('Оберіть файл зображення.', 'error')
    return
  }

  if (photoSource.value.startsWith('blob:')) {
    URL.revokeObjectURL(photoSource.value)
  }

  photoSource.value = URL.createObjectURL(file)
  photoScale.value = 1
  photoOffsetX.value = 0
  photoOffsetY.value = 0
  photoEditorOpen.value = true
  event.target.value = ''
}

function startCropDrag(event) {
  cropDragging.value = true
  cropDragStart.value = {
    x: event.clientX,
    y: event.clientY,
    offsetX: photoOffsetX.value,
    offsetY: photoOffsetY.value,
  }
  event.currentTarget.setPointerCapture(event.pointerId)
}

function moveCrop(event) {
  if (!cropDragging.value) return

  const size = 230
  const maxOffset = size * (photoScale.value - 1) / 2
  photoOffsetX.value = Math.min(maxOffset, Math.max(-maxOffset, cropDragStart.value.offsetX + event.clientX - cropDragStart.value.x))
  photoOffsetY.value = Math.min(maxOffset, Math.max(-maxOffset, cropDragStart.value.offsetY + event.clientY - cropDragStart.value.y))
}

function changePhotoScale(amount) {
  photoScale.value = Math.min(3, Math.max(1, Number((photoScale.value + amount).toFixed(2))))
  const maxOffset = 230 * (photoScale.value - 1) / 2
  photoOffsetX.value = Math.min(maxOffset, Math.max(-maxOffset, photoOffsetX.value))
  photoOffsetY.value = Math.min(maxOffset, Math.max(-maxOffset, photoOffsetY.value))
}

function stopCropDrag() {
  cropDragging.value = false
}

function cancelPhotoCrop() {
  photoEditorOpen.value = false
  if (photoSource.value.startsWith('blob:')) {
    URL.revokeObjectURL(photoSource.value)
  }
  photoSource.value = ''
}

function applyPhotoCrop() {
  const image = photoImage.value

  if (!image || !image.complete || !image.naturalWidth) {
    showNotice('Не вдалося завантажити фотографію.', 'error')
    return
  }

  const size = 500
  const canvas = document.createElement('canvas')
  const context = canvas.getContext('2d')
  if (!context) {
    showNotice('Не вдалося обробити фотографію.', 'error')
    return
  }

  canvas.width = size
  canvas.height = size

  const baseScale = Math.max(size / image.naturalWidth, size / image.naturalHeight)
  const factor = size / 230

  context.translate(size / 2 + photoOffsetX.value * factor, size / 2 + photoOffsetY.value * factor)
  context.scale(photoScale.value, photoScale.value)
  context.drawImage(
    image,
    -image.naturalWidth * baseScale / 2,
    -image.naturalHeight * baseScale / 2,
    image.naturalWidth * baseScale,
    image.naturalHeight * baseScale
  )
  photoPreview.value = canvas.toDataURL('image/jpeg', 0.9)
  cancelPhotoCrop()
  showNotice('Фотографію оновлено.')
}

function removePhoto() {
  if (photoPreview.value.startsWith('blob:')) {
    URL.revokeObjectURL(photoPreview.value)
  }

  photoPreview.value = ''
  showNotice('Фотографію видалено з попереднього перегляду.')
}

function openBookingForm() {
  showBookingForm.value = !showBookingForm.value
  notice.value = ''
}

function loadAvailableSlots() {
  bookingForm.value.start_time = ''
  availableSlots.value = []
  if (!bookingForm.value.service || !bookingForm.value.date) return
  showNotice('Оберіть зручний час для запису.', 'info')
}

function submitBooking() {
  if (!bookingForm.value.customer_name.trim() || !bookingForm.value.customer_phone.trim() || !bookingForm.value.service || !bookingForm.value.date || !bookingForm.value.start_time) {
    showNotice('Заповніть усі поля запису.', 'error')
    return
  }
  const selectedService = services.value.find(item => String(item.id) === String(bookingForm.value.service))
  bookings.value.unshift({
    id: Date.now(),
    customerName: bookingForm.value.customer_name,
    customerPhone: bookingForm.value.customer_phone,
    serviceName: selectedService?.name || 'Послуга',
    date: bookingForm.value.date,
    startTime: bookingForm.value.start_time,
    status: 'PENDING',
  })
  bookingForm.value = { customer_name: '', customer_phone: '', service: '', date: '', start_time: '' }
  availableSlots.value = []
  showBookingForm.value = false
  showNotice('Запис створено.')
}

function openNewService() {
  editingServiceId.value = null
  serviceForm.value = { name: '', description: '', duration: 60, price: '' }
  showServiceForm.value = true
  notice.value = ''
}

function editService(service) {
  editingServiceId.value = service.id
  serviceForm.value = { name: service.name, description: service.description || '', duration: service.duration, price: service.price }
  showServiceForm.value = true
  notice.value = ''
}

function saveService() {
  if (!serviceForm.value.name.trim() || Number(serviceForm.value.price) < 0 || !serviceForm.value.duration) {
    showNotice('Заповніть назву, тривалість і коректну ціну.', 'error')
    return
  }
  if (editingServiceId.value !== null) {
    const index = services.value.findIndex(item => item.id === editingServiceId.value)
    if (index !== -1) services.value[index] = { ...services.value[index], ...serviceForm.value, price: Number(serviceForm.value.price) }
    showNotice('Послугу оновлено.')
  } else {
    services.value.push({ id: Date.now(), ...serviceForm.value, price: Number(serviceForm.value.price), is_active: true })
    showNotice('Послугу додано.')
  }
  showServiceForm.value = false
  
}

function deleteService(id) {
  if (!window.confirm('Видалити цю послугу?')) return
  services.value = services.value.filter(item => item.id !== id)
  if (String(bookingForm.value.service) === String(id)) {
    bookingForm.value.service = ''
  }
  showNotice('Послугу видалено.')
}

function saveProfile() {
  if (!profile.value.name.trim() || !profile.value.last_name.trim()) {
    showNotice("Вкажіть ім'я та прізвище майстра.", 'error')
    return
  }
  savedProfile.value = true
  showNotice('Профіль оновлено.')
}

function cancelProfileChanges() {
  notice.value = ''
}

function bookingStatusLabel(status) {
  const labels = {
    PENDING: 'Очікує підтвердження',
    CONFIRMED: 'Підтверджено',
    CANCELLED: 'Скасовано',
    REJECTED: 'Відхилено',
    COMPLETED: 'Завершено',
  }

  return labels[status] || status || 'Не визначено'
}

function changeBookingStatus(booking, status) {
  booking.status = status
  showNotice('Статус запису змінено.')
}

function deleteBooking(id) {
  if (!window.confirm('Видалити цей запис?')) return
  bookings.value = bookings.value.filter(item => item.id !== id)
  showNotice('Запис видалено.')
}
</script>


<template>
  <div class="master-page">
    <section class="master-hero">
      <div class="page-container">
        <h1>Панель майстра</h1>
        <p>Керування записами, послугами та робочим графіком.</p>
      </div>
    </section>

    <section class="dashboard-section">
      <div class="page-container">
        <div class="welcome-block">
          <div class="master-avatar">
            <img
              v-if="photoPreview"
              :src="photoPreview"
              alt="Фото майстра"
            />
            <i v-else class="fa-regular fa-user"></i>
          </div>

          <div>
            <h2>
              {{ profile.name || "Профіль майстра" }}
              {{ profile.last_name }}
            </h2>
            <p>
              {{ profile.specialization || "Особиста панель керування" }}
            </p>
          </div>
        </div>

        <div class="dashboard-layout">
          <aside class="dashboard-sidebar">
            <h3>Керування</h3>

            <nav class="sidebar-navigation">
              <button
                v-for="tab in tabs"
                :key="tab.id"
                type="button"
                class="sidebar-button"
                :class="{ active: activeTab === tab.id }"
                :aria-pressed="activeTab === tab.id"
                @click="activeTab = tab.id"
              >
                <i :class="tab.icon"></i>
                {{ tab.title }}
              </button>
            </nav>
          </aside>

          <main class="dashboard-content">
            <section v-if="activeTab === 'bookings'">
              <div class="content-heading">
                <div><span class="section-label">КЛІЄНТИ</span><h2>Записи клієнтів</h2></div>
                <span class="item-count">Записів: {{ bookings.length }}</span>
              </div>
              <div class="manual-booking">
                <button type="button" class="add-booking-button" @click="openBookingForm">
                  <i class="fa-solid fa-plus"></i>{{ showBookingForm ? 'Закрити форму' : 'Додати запис' }}
                </button>
                <form v-if="showBookingForm" class="booking-form" @submit.prevent="submitBooking">
                  <h3>Новий запис</h3>
                  <label>Ім'я клієнта<input v-model.trim="bookingForm.customer_name" required maxlength="150"></label>
                  <label>Номер телефону<input v-model.trim="bookingForm.customer_phone" type="tel" required placeholder="+380XXXXXXXXX"></label>
                  
<label>
  Послуга
  <select v-model="bookingForm.service" required @change="loadAvailableSlots">
    <option value="" disabled>Оберіть послугу</option>
    <option
      v-for="service in activeServices"
      :key="service.id"
      :value="service.id"
    >
      {{ service.name }} — {{ service.price }} грн · {{ service.duration }} хв
    </option>
  </select>
</label>

<p v-if="!activeServices.length" class="helper-text">
  Спочатку додайте послуги у вкладці «Послуги».
</p>

                  <label>Дата<input v-model="bookingForm.date" type="date" required @change="loadAvailableSlots"></label>
                  <label>Час<input v-model="bookingForm.start_time" type="time" required></label>
                  <p class="helper-text">Вкажіть час початку запису.</p>
                  <button type="submit" class="add-booking-button">Створити запис</button>
                </form>
              </div>
              <div v-if="notice" class="form-message" :class="noticeType">{{ notice }}</div>
              <div v-if="bookings.length" class="booking-list">
                <article v-for="booking in bookings" :key="booking.id" class="master-service-card">
                  <div><h3>{{ booking.customerName }}</h3><p>{{ booking.customerPhone }} · {{ booking.serviceName }}</p><p>{{ booking.date }} · {{ booking.startTime }}</p><p>Статус: {{ bookingStatusLabel(booking.status) }}</p></div>
                  <div class="card-actions">
                    <button type="button" class="small-action" @click="changeBookingStatus(booking, 'CONFIRMED')">Підтвердити</button>
                    <button type="button" class="small-action danger" @click="deleteBooking(booking.id)">Видалити</button>
                  </div>
                </article>
              </div>
              <p v-else class="empty-message">Записів поки немає. Натисни «Додати запис», щоб створити перший.</p>
            </section>

            <section v-if="activeTab === 'services'">
              <div class="content-heading"><div><span class="section-label">ПРОЦЕДУРИ</span><h2>Мої послуги</h2></div>
                <button type="button" class="add-booking-button" @click="openNewService"><i class="fa-solid fa-plus"></i> Додати послугу</button>
              </div>
              <form v-if="showServiceForm" class="booking-form" @submit.prevent="saveService">
                <h3>{{ editingServiceId !== null ? 'Редагувати послугу' : 'Нова послуга' }}</h3>
                <label>Назва послуги<input v-model.trim="serviceForm.name" required maxlength="150"></label>
                <label>Опис<textarea v-model.trim="serviceForm.description" rows="3"></textarea></label>
                <label>Тривалість (хвилин)<input v-model.number="serviceForm.duration" type="number" min="5" step="5" required></label>
                <label>Ціна (грн)<input v-model.number="serviceForm.price" type="number" min="0" step="1" required></label>
                <div class="card-actions"><button class="add-booking-button" type="submit">Зберегти послугу</button><button class="small-action" type="button" @click="showServiceForm = false">Скасувати</button></div>
              </form>
              <div v-if="notice" class="form-message" :class="noticeType">{{ notice }}</div>
              <div v-if="services.length" class="service-list">
                <article v-for="service in services" :key="service.id" class="master-service-card">
                  <div><h3>{{ service.name }}</h3><p>{{ service.description }}</p><p><i class="fa-regular fa-clock"></i> {{ service.duration }} хв</p></div>
                  <div class="card-actions"><strong>{{ service.price }} грн</strong><button type="button" class="small-action" @click="editService(service)">Редагувати</button><button type="button" class="small-action danger" @click="deleteService(service.id)">Видалити</button></div>
                </article>
              </div>
              <p v-else class="empty-message">Послуг поки немає. Додай послуги, щоб вони відображалися у списку.</p>
            </section>

            <section v-if="activeTab === 'schedule'">
              <MasterSchedule />
            </section>

            <section
              v-if="activeTab === 'profile'"
              class="profile-section"
            >
              <div class="content-heading">
                <div>
                  <span class="section-label">ПРОФІЛЬ</span>
                  <h2>Про мене</h2>
                  <p>Розкажи клієнтам більше про себе та свою роботу.</p>
                </div>
              </div>

              <form class="profile-form" @submit.prevent="saveProfile">
                <div class="profile-photo">
                  <div class="photo-placeholder">
                    <img
                      v-if="photoPreview"
                      :src="photoPreview"
                      alt="Фото майстра"
                    />
                    <i v-else class="fa-regular fa-user"></i>
                  </div>

                  <div>
                    <h3>Фотографія профілю</h3>
                    <p>Додай фото, щоб клієнти могли тебе впізнати.</p>

                    
<div class="photo-actions">
  <label class="upload-button">
    {{ photoPreview ? 'Змінити фотографію' : 'Обрати фотографію' }}
    <input
      type="file"
      accept="image/jpeg,image/png,image/webp"
      @change="choosePhoto"
    />
  </label>

  <button
    v-if="photoPreview"
    type="button"
    class="small-action danger"
    @click="removePhoto"
  >
    Видалити фото
  </button>
</div>

                  </div>
                </div>

                <div v-if="photoEditorOpen" class="photo-editor-overlay" @click.self="cancelPhotoCrop">
                  <div class="photo-editor" role="dialog" aria-modal="true" aria-labelledby="photo-editor-title">
                    <h3 id="photo-editor-title">Редагування фотографії</h3>
                    <p class="photo-editor-hint">Перетягуй фотографію мишкою, щоб змінити її розташування.</p>

                    <div
                      class="crop-circle"
                      :class="{ dragging: cropDragging }"
                      @pointerdown="startCropDrag"
                      @pointermove="moveCrop"
                      @pointerup="stopCropDrag"
                      @pointercancel="stopCropDrag"
                    >
                      <img
                        ref="photoImage"
                        :src="photoSource"
                        :style="{
                          transform: `translate(-50%, -50%) translate(${photoOffsetX}px, ${photoOffsetY}px) scale(${photoScale})`
                        }"
                        alt="Попередній перегляд кадрування"
                        draggable="false"
                      />
                    </div>

                    <div class="photo-zoom-controls">
                      <button type="button" class="photo-zoom-button" aria-label="Зменшити фото" :disabled="photoScale <= 1" @click="changePhotoScale(-0.1)">−</button>
                      <span>Масштаб {{ Math.round(photoScale * 100) }}%</span>
                      <button type="button" class="photo-zoom-button" aria-label="Збільшити фото" :disabled="photoScale >= 3" @click="changePhotoScale(0.1)">+</button>
                    </div>

                    <div class="card-actions photo-editor-actions">
                      <button type="button" class="add-booking-button" @click="applyPhotoCrop">Застосувати</button>
                      <button type="button" class="small-action" @click="cancelPhotoCrop">Скасувати</button>
                    </div>
                  </div>
                </div>

                <div class="profile-grid">
                  <label>
                    Ім'я
                    <input
                      v-model.trim="profile.name"
                      type="text"
                      maxlength="150"
                      placeholder="Твоє ім'я"
                    />
                  </label>

                  <label>
                    Прізвище
                    <input
                      v-model.trim="profile.last_name"
                      type="text"
                      maxlength="150"
                      placeholder="Твоє прізвище"
                    />
                  </label>

                  
<div class="specialization-field">
  <label>Напрями роботи</label>

  <button
    type="button"
    class="specialization-trigger"
    @click="showSpecializationDropdown = !showSpecializationDropdown"
  >
    <span>
      {{ selectedSpecializations.length
        ? `Обрано: ${selectedSpecializations.length}`
        : 'Оберіть напрями роботи' }}
    </span>
    <i class="fa-solid fa-chevron-down"></i>
  </button>

  <div v-if="showSpecializationDropdown" class="specialization-dropdown">
    <label
      v-for="option in specializationOptions"
      :key="option"
      class="specialization-option"
    >
      <input
        type="checkbox"
        :checked="selectedSpecializations.includes(option)"
        @change="toggleSpecialization(option)"
      />
      {{ option }}
    </label>
  </div>

  <div v-if="selectedSpecializations.length" class="selected-specializations">
    <span v-for="item in selectedSpecializations" :key="item">
      {{ item }}
    </span>
  </div>
</div>


                  <label>
                    Досвід роботи (років)
                    <input
                      v-model.number="profile.experience_years"
                      type="number"
                      min="0"
                      max="80"
                      placeholder="Наприклад, 3"
                    />
                  </label>

                  <label class="full-field">
                    Про мене
                    <textarea
                      v-model.trim="profile.about"
                      rows="5"
                      maxlength="1500"
                      placeholder="Розкажи про свій досвід, підхід до роботи та послуги..."
                    ></textarea>
                  </label>
                </div>
                <div v-if="notice" class="form-message" :class="noticeType">{{ notice }}</div>
                <div class="card-actions profile-actions">
                  <button type="submit" class="add-booking-button">Зберегти зміни</button>
                  <button type="button" class="small-action" @click="cancelProfileChanges">Скасувати</button>
                </div>
              </form>
            </section>
          </main>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');

.master-page {
  color: #4C293D;
  background: #FFF9FA;
  font-family: 'Manrope', sans-serif;
}

.page-container {
  width: 100%;
  max-width: 1180px;
  margin: 0 auto;
  padding: 0 20px;
}

.master-hero {
  padding: 65px 0;
  background: linear-gradient(135deg, #FFFAFB 0%, #F8E8EE 100%);
  text-align: center;
}

.master-hero h1 {
  margin: 15px 0;
  font-family: 'Cormorant Garamond', serif;
  font-size: clamp(38px, 5vw, 54px);
  font-weight: 600;
  color: #4C293D;
}

.master-hero p {
  margin: 0;
  color: #705465;
  font-size: 14px;
}

.dashboard-section {
  padding: 50px 0 90px;
}

.welcome-block {
  display: flex;
  align-items: center;
  gap: 18px;
  margin-bottom: 30px;
}

.master-avatar {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 65px;
  height: 65px;
  flex-shrink: 0;
  overflow: hidden;
  border-radius: 18px;
  background: #F8E8EE;
  color: #B77A94;
  font-size: 27px;
}

.master-avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.welcome-block h2 {
  margin: 0 0 5px;
  color: #4C293D;
  font-family: 'Cormorant Garamond', serif;
  font-size: 26px;
  font-weight: 600;
}

.welcome-block p {
  margin: 0;
  color: #A18A98;
  font-size: 13px;
}

.dashboard-layout {
  display: grid;
  grid-template-columns: 230px minmax(0, 1fr);
  align-items: start;
  gap: 25px;
}

.dashboard-sidebar,
.dashboard-content {
  background: #FFFFFF;
  border: 1px solid #EEDCE4;
  border-radius: 18px;
  box-shadow: 0 5px 20px rgba(112, 64, 86, 0.04);
}

.dashboard-sidebar {
  padding: 22px 14px;
}

.dashboard-sidebar h3 {
  padding: 0 12px;
  margin-bottom: 20px;
  color: #4C293D;
  font-family: 'Cormorant Garamond', serif;
  font-size: 20px;
  font-weight: 600;
}

.sidebar-navigation {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.sidebar-button {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 13px 15px;
  background: transparent;
  border: none;
  border-radius: 10px;
  color: #705465;
  text-align: left;
  font-family: 'Manrope', sans-serif;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: background .2s, color .2s;
}

.sidebar-button i {
  width: 20px;
  color: #B77A94;
}

.sidebar-button:hover,
.sidebar-button.active {
  background: #F8E8EE;
  color: #B77A94;
}

.sidebar-button.active {
  font-weight: 800;
}

.dashboard-content {
  min-height: 400px;
  padding: 28px;
  min-width: 0;
}

.content-heading {
  display: flex;
  justify-content: space-between;
  align-items: end;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 28px;
}

.section-label {
  color: #B77A94;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 2.5px;
}

.content-heading h2 {
  margin: 10px 0 0;
  color: #4C293D;
  font-family: 'Cormorant Garamond', serif;
  font-size: 34px;
  font-weight: 600;
}

.content-heading p {
  margin: 10px 0 0;
  color: #A18A98;
  font-size: 13px;
}

.item-count {
  color: #A18A98;
  font-size: 12px;
}

.booking-list,
.service-list {
  display: grid;
  gap: 18px;
}

.empty-message {
    margin-top: 18px;
    padding: 35px;
    color: #A18A98;
    text-align: center;
    background: #FFFAFB;
    border: 1px solid #EEDCE4;
    border-radius: 12px;
    font-size: 13px;
}


.master-service-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 18px;
  padding: 22px;
  border: 1px solid #EEDCE4;
  border-radius: 14px;
  background: #FFFFFF;
}

.master-service-card h3 {
  margin-bottom: 9px;
  color: #4C293D;
  font-family: 'Cormorant Garamond', serif;
  font-size: 22px;
  font-weight: 600;
}

.master-service-card p {
  margin: 0;
  color: #A18A98;
  font-size: 13px;
}

.master-service-card p i {
  color: #B77A94;
  margin-right: 5px;
}

.master-service-card strong {
  color: #B77A94;
  font-family: 'Cormorant Garamond', serif;
  font-size: 24px;
}

.profile-section {
  width: 100%;
  font-family: 'Manrope', sans-serif;
}

.profile-form {
  display: flex;
  flex-direction: column;
  gap: 28px;
  width: 100%;
}

.profile-photo {
  display: flex;
  align-items: center;
  gap: 22px;
  padding: 24px;
  background: #FFFAFB;
  border: 1px solid #EEDCE4;
  border-radius: 15px;
}

.photo-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 105px;
  height: 105px;
  flex-shrink: 0;
  overflow: hidden;
  border-radius: 50%;
  background: #F8E8EE;
  color: #B77A94;
  font-size: 34px;
}

.photo-placeholder img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.profile-photo h3 {
  margin: 0 0 8px;
  color: #4C293D;
  font-family: 'Cormorant Garamond', serif;
  font-size: 24px;
}

.profile-photo p {
  margin: 0 0 14px;
  color: #A18A98;
  font-size: 13px;
}

.upload-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 10px 17px;
  border: 1px solid #D9A9BA;
  border-radius: 9px;
  background: #F8E8EE;
  color: #A96682;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}

.upload-button input {
  display: none;
}

.profile-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 22px;
  width: 100%;
}

.profile-grid label {
  display: flex;
  flex-direction: column;
  gap: 9px;
  color: #705465;
  font-size: 13px;
  font-weight: 700;
}

.profile-grid input,
.profile-grid textarea {
  width: 100%;
  box-sizing: border-box;
  padding: 13px 15px;
  border: 1px solid #EEDCE4;
  border-radius: 9px;
  background: #FFFAFB;
  color: #4C293D;
  font-family: 'Manrope', sans-serif;
  font-size: 13px;
  font-weight: 400;
  outline: none;
  transition: .2s;
}

.profile-grid input:focus,
.profile-grid textarea:focus {
  border-color: #C88FA6;
  box-shadow: 0 0 0 3px rgba(200, 143, 166, .13);
}

.profile-grid input {
  min-height: 45px;
}

.profile-grid textarea {
  min-height: 130px;
  resize: vertical;
  line-height: 1.7;
}

.profile-grid .full-field {
  grid-column: 1 / -1;
}

@media (max-width: 900px) {
  .dashboard-layout {
    grid-template-columns: 1fr;
  }

  .sidebar-navigation {
    flex-direction: row;
    flex-wrap: wrap;
  }

  .sidebar-button {
    width: auto;
  }
}

@media (max-width: 650px) {
  .profile-grid {
    grid-template-columns: 1fr;
  }

  .profile-grid .full-field {
    grid-column: auto;
  }

  .profile-photo {
    align-items: flex-start;
    flex-direction: column;
  }
}

@media (max-width: 576px) {
  .master-hero {
    padding: 50px 0;
  }

  .dashboard-section {
    padding: 35px 0 60px;
  }

  .dashboard-content {
    padding: 20px;
  }

  .content-heading h2 {
    font-size: 29px;
  }

  .sidebar-button {
    padding: 10px;
    font-size: 12px;
  }
}


.manual-booking {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 18px;
    margin-top: 30px;
    margin-bottom: 18px;
}

.add-booking-button {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 9px;
    padding: 13px 22px;
    border: none;
    border-radius: 12px;
    background: #b33791;
    color: white;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.2s ease;
}

.add-booking-button:hover {
    background: #922671;
}

.add-booking-button:disabled {
    opacity: 0.5;
    cursor: not-allowed;
}

.booking-form {
    display: grid;
    gap: 17px;
    margin-top: 20px;
    padding: 25px;
    border: 1px solid #f1d8e9;
    border-radius: 16px;
    background: #fefafe;
    width: 100%;
    box-sizing: border-box;
}

.booking-form h3 {
    margin: 0 0 5px;
    color: #460233;
    font-size: 21px;
}

.booking-form label {
    display: grid;
    gap: 8px;
    color: #76556c;
    font-size: 14px;
    font-weight: 600;
}

.booking-form input,
.booking-form select {
    width: 100%;
    min-height: 45px;
    padding: 10px 13px;
    border: 1px solid #e9cddd;
    border-radius: 9px;
    background: white;
    color: #460233;
    font: inherit;
}

.booking-form input:focus,
.booking-form select:focus {
    outline: 2px solid #e8b9d8;
    border-color: #b33791;
}

.form-error {
    margin-top: 15px;
    color: #b42342;
    font-size: 14px;
}

.form-success {
    margin-top: 15px;
    color: #287345;
    font-size: 14px;
}

.profile-local-note {
    color: #A18A98;
    font-size: 12px;
}


.form-message { margin: 18px 0; padding: 12px 15px; border-radius: 10px; font-size: 13px; }
.form-message.success { background: #eef8f0; color: #287345; }
.form-message.error { background: #fff0f1; color: #b42342; }
.form-message.info, .helper-text { background: #fff7fb; color: #93617c; }
.helper-text { padding: 10px 12px; border-radius: 8px; font-size: 12px; }
.card-actions { display: flex; align-items: center; flex-wrap: wrap; gap: 9px; }
.small-action { padding: 9px 13px; border: 1px solid #e9cddd; border-radius: 9px; background: #fff7fb; color: #8c5274; font: inherit; font-size: 12px; cursor: pointer; }
.small-action:hover { background: #f8e8ee; }
.small-action.danger { color: #b42342; border-color: #f0cbd1; }
.profile-actions { justify-content: flex-start; }
.master-service-card p { margin-top: 7px; }


.photo-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}

.specialization-field {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 10px;
  color: #705465;
  font-size: 13px;
  font-weight: 700;
}

.specialization-trigger {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  min-height: 45px;
  padding: 12px 15px;
  border: 1px solid #EEDCE4;
  border-radius: 9px;
  background: #FFFAFB;
  color: #705465;
  cursor: pointer;
  font: inherit;
}

.specialization-dropdown {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  padding: 17px;
  border: 1px solid #EEDCE4;
  border-radius: 12px;
  background: white;
  box-shadow: 0 8px 24px rgba(112, 64, 86, 0.08);
}

.specialization-option {
  display: flex;
  align-items: center;
  gap: 9px;
  font-weight: 500;
  cursor: pointer;
}

.specialization-option input {
  accent-color: #B33791;
}

.selected-specializations {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.selected-specializations span {
  padding: 7px 11px;
  border-radius: 20px;
  background: #F8E8EE;
  color: #A96682;
  font-size: 12px;
}

@media (max-width: 600px) {
  .specialization-dropdown {
    grid-template-columns: 1fr;
  }
}


.specialization-option {
    display: flex;
    flex-direction: row;
    align-items: center;
    gap: 9px;
    font-size: 13px;
    font-weight: 500;
}

.specialization-option input[type="checkbox"] {
    width: 17px;
    height: 17px;
    min-height: 17px;
    flex: 0 0 17px;
    margin: 0;
    padding: 0;
    accent-color: #B33791;
    cursor: pointer;
}

.specialization-dropdown {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px 20px;
    padding: 16px;
}

.specialization-option {
    min-width: 0;
}

.specialization-option input {
    width: 17px;
    height: 17px;
}


.photo-editor-overlay {
  position: fixed;
  inset: 0;
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow-y: auto;
  padding: 20px;
  background: rgba(55, 30, 43, .55);
}

.photo-editor {
  display: grid;
  gap: 16px;
  width: min(100%, 430px);
  max-height: calc(100vh - 40px);
  overflow-y: auto;
  padding: 25px;
  border: 1px solid #EEDCE4;
  border-radius: 18px;
  background: #FFFFFF;
  box-shadow: 0 15px 50px rgba(0, 0, 0, .15);
}

.photo-editor h3 {
  margin: 0;
  color: #4C293D;
  font-family: 'Cormorant Garamond', serif;
  font-size: 27px;
}

.photo-editor-hint {
  margin: -8px 0 0;
  color: #A18A98;
  font-size: 12px;
  line-height: 1.6;
}

.crop-circle {
  position: relative;
  width: 230px;
  height: 230px;
  margin: 0 auto;
  overflow: hidden;
  border: 3px solid #F1D8E5;
  border-radius: 50%;
  background: #F8E8EE;
  cursor: grab;
  touch-action: none;
}

.crop-circle.dragging {
  cursor: grabbing;
}

.crop-circle img {
  position: absolute;
  top: 50%;
  left: 50%;
  display: block;
  width: 100%;
  height: 100%;
  max-width: none;
  object-fit: cover;
  object-position: center;
  transform-origin: center center;
  user-select: none;
  pointer-events: none;
  -webkit-user-drag: none;
}

.photo-zoom-controls {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 18px;
  color: #705465;
  font-size: 13px;
  font-weight: 600;
}

.photo-zoom-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 38px;
  height: 38px;
  border: 1px solid #EEDCE4;
  border-radius: 50%;
  background: #F8E8EE;
  color: #A96682;
  font-size: 23px;
  cursor: pointer;
}

.photo-zoom-button:disabled {
  opacity: .4;
  cursor: not-allowed;
}

.photo-editor-actions {
  margin-top: 4px;
}

.specialization-option {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 9px;
  min-width: 0;
  font-size: 13px;
  font-weight: 500;
}

.specialization-option input[type="checkbox"] {
  width: 17px;
  height: 17px;
  min-height: 17px;
  flex: 0 0 17px;
  margin: 0;
  padding: 0;
  accent-color: #B33791;
  cursor: pointer;
}

@media (max-width: 480px) {
  .photo-editor {
    padding: 20px;
  }

  .crop-circle {
    width: 200px;
    height: 200px;
  }
}

</style>
