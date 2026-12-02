<script setup>
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import {
    getWeeklySchedule, saveWeeklyScheduleDay,
    getMasterSchedule, saveDateWorkHours, setDateDayOff, resetDateSchedule,
} from '../services/api'

const dayNames = ['Понеділок', 'Вівторок', 'Середа', 'Четвер', "П'ятниця", 'Субота', 'Неділя']
const weeklySchedule = ref(dayNames.map((day, weekday) => ({
    day, weekday, is_configured: false, intervals: [],
})))
const editWeekday = ref(null)
const weeklyEditIntervals = ref([])
const busy = ref(false)
const loading = ref(true)
const now = new Date()
const today = [now.getFullYear(), String(now.getMonth() + 1).padStart(2, '0'), String(now.getDate()).padStart(2, '0')].join('-')
const selectedDate = ref(today)
const dateEditor = ref(null)
const intervals = ref([])
const isDayOff = ref(false)
const errorMessage = ref('')
const successMessage = ref('')
const dateOverrides = reactive({})
const effectiveSource = ref('unset')
let latestDateRequest = 0

function getWeekdayIndex(date) {
    const day = new Date(`${date}T12:00:00`).getDay()
    return (day + 6) % 7
}
const selectedWeekday = computed(() => selectedDate.value
    ? dayNames[getWeekdayIndex(selectedDate.value)] : '')
const hasOverride = computed(() => effectiveSource.value === 'date')
const savedDates = computed(() => Object.keys(dateOverrides).sort())
function formatDate(date) {
    return new Date(`${date}T12:00:00`).toLocaleDateString('uk-UA')
}
function formatIntervals(items) {
    if (!items?.length) return 'Вихідний'
    return items.map(item => `${item.start}–${item.end}`).join(', ')
}
function fromApiIntervals(items) {
    return (items || []).map(item => ({
        start: String(item.start_time).slice(0, 5), end: String(item.end_time).slice(0, 5),
    }))
}
function toApiIntervals(items) {
    const sorted = items.map(item => ({ ...item })).sort((a, b) => a.start.localeCompare(b.start))
    for (let i = 0; i < sorted.length; i++) {
        const item = sorted[i]
        if (!item.start || !item.end || item.start >= item.end || (i && item.start < sorted[i - 1].end)) {
            throw new Error('Перевірте години: інтервали не повинні перетинатися.')
        }
    }
    return sorted.map(item => ({ start_time: item.start, end_time: item.end }))
}
async function refreshWeekly() {
    const result = await getWeeklySchedule()
    if (!Array.isArray(result) || result.length !== 7) throw new Error('Сервер повернув некоректний тижневий графік.')
    weeklySchedule.value = result.map((item, weekday) => ({
        weekday, day: item.weekday_name || dayNames[weekday], is_configured: item.is_configured,
        intervals: fromApiIntervals(item.intervals),
    }))
}
async function loadDateSchedule() {
    const requestId = ++latestDateRequest
    errorMessage.value = ''
    successMessage.value = ''
    if (!selectedDate.value) { intervals.value = []; return }
    try {
        const result = await getMasterSchedule(selectedDate.value)
        if (requestId !== latestDateRequest) return
        effectiveSource.value = result.source
        intervals.value = fromApiIntervals(result.intervals)
        isDayOff.value = Boolean(result.is_day_off)
        if (result.source === 'date') dateOverrides[selectedDate.value] = intervals.value.map(item => ({ ...item }))
        else delete dateOverrides[selectedDate.value]
    } catch (error) {
        if (requestId === latestDateRequest) errorMessage.value = error.message || 'Не вдалося отримати графік.'
    }
}
onMounted(async () => {
    loading.value = true
    try { await refreshWeekly(); await loadDateSchedule() }
    catch (error) { errorMessage.value = error.message || 'Не вдалося завантажити графік.' }
    finally { loading.value = false }
})
function startWeeklyEdit(index) {
    editWeekday.value = index
    weeklyEditIntervals.value = weeklySchedule.value[index].intervals.map(item => ({ ...item }))
    errorMessage.value = ''
    successMessage.value = ''
}
function addWeeklyInterval() { weeklyEditIntervals.value.push({ start: '', end: '' }) }
function removeWeeklyInterval(index) { weeklyEditIntervals.value.splice(index, 1) }
async function saveWeeklyDay(index) {
    if (busy.value) return
    errorMessage.value = ''
    successMessage.value = ''
    let normalized
    try { normalized = toApiIntervals(weeklyEditIntervals.value) }
    catch (error) { errorMessage.value = error.message; return }
    busy.value = true
    try {
        await saveWeeklyScheduleDay(index, normalized)
        await refreshWeekly()
        editWeekday.value = null
        await loadDateSchedule()
        successMessage.value = 'Тижневий графік збережено.'
    } catch (error) { errorMessage.value = error.message || 'Не вдалося зберегти графік.' }
    finally { busy.value = false }
}
function addInterval() {
    isDayOff.value = false
    intervals.value.push({ start: '', end: '' })
    errorMessage.value = ''
    successMessage.value = ''
}
function removeInterval(index) {
    intervals.value.splice(index, 1)
    errorMessage.value = ''
    successMessage.value = ''
}
async function saveDateSchedule() {
    if (busy.value) return
    errorMessage.value = ''
    successMessage.value = ''
    if (!selectedDate.value || selectedDate.value < today) {
        errorMessage.value = 'Оберіть сьогоднішню або майбутню дату.'
        return
    }
    let normalized = []
    if (!isDayOff.value) {
        if (!intervals.value.length) {
            errorMessage.value = 'Додайте інтервал або позначте день вихідним.'
            return
        }
        try { normalized = toApiIntervals(intervals.value) }
        catch (error) { errorMessage.value = error.message; return }
    }
    busy.value = true
    try {
        if (isDayOff.value) await setDateDayOff(selectedDate.value)
        else await saveDateWorkHours(selectedDate.value, normalized)
        await loadDateSchedule()
        successMessage.value = 'Графік для дати збережено в базі даних.'
    } catch (error) { errorMessage.value = error.message || 'Не вдалося зберегти дату.' }
    finally { busy.value = false }
}
async function resetDateScheduleForSelectedDate() {
    if (busy.value || !hasOverride.value) return
    errorMessage.value = ''
    successMessage.value = ''
    busy.value = true
    try {
        await resetDateSchedule(selectedDate.value)
        delete dateOverrides[selectedDate.value]
        await loadDateSchedule()
        successMessage.value = 'Відновлено тижневий графік для цієї дати.'
    } catch (error) { errorMessage.value = error.message || 'Не вдалося скинути зміну.' }
    finally { busy.value = false }
}
async function chooseSavedDate(date) {
    selectedDate.value = date
    await loadDateSchedule()
    await nextTick()
    dateEditor.value?.scrollIntoView({ behavior: 'smooth', block: 'center' })
}
</script>

<template>
    <section class="master-schedule">
        <div class="section-heading">
            <span class="section-label">РОБОЧИЙ ЧАС</span>
            <h2>Мій графік</h2>

            <p>
                Переглядай звичайний графік та налаштовуй
                окремі дати для запису клієнтів.
            </p>
        </div>

        <div class="schedule-block">
            <h3>Звичайний тижневий графік</h3>

            <p v-if="loading" class="hint">Завантажуємо графік з сервера...</p>
            <div class="weekly-list">
                <div v-for="item in weeklySchedule" :key="item.weekday" class="weekly-row"
                    style="flex-wrap: wrap; gap: 12px;">
                    <strong>{{ item.day }}</strong>
                    <span>{{ item.is_configured ? formatIntervals(item.intervals) : 'Не налаштовано' }}</span>
                    <button type="button" class="outline-button" :disabled="busy"
                        @click="startWeeklyEdit(item.weekday)">Змінити</button>
                    <div v-if="editWeekday === item.weekday" style="width: 100%; display: grid; gap: 12px;">
                        <div v-for="(interval, index) in weeklyEditIntervals" :key="index" class="interval-row">
                            <label>Початок <input v-model="interval.start" type="time" /></label>
                            <label>Кінець <input v-model="interval.end" type="time" /></label>
                            <button type="button" class="remove-button" @click="removeWeeklyInterval(index)"
                                :aria-label="`Видалити інтервал ${index + 1}`"><i
                                    class="fa-solid fa-trash"></i></button>
                        </div>
                        <div class="schedule-actions">
                            <button type="button" class="outline-button" @click="addWeeklyInterval">Додати
                                інтервал</button>
                            <button type="button" class="save-button" :disabled="busy"
                                @click="saveWeeklyDay(item.weekday)">Зберегти день</button>
                            <button type="button" class="outline-button" @click="editWeekday = null">Скасувати</button>
                        </div>
                        <p class="hint">Порожній список інтервалів — регулярний вихідний.</p>
                    </div>
                </div>
            </div>
        </div>

        <div ref="dateEditor" class="schedule-block">
            <h3>Налаштувати конкретну дату</h3>

            <p class="hint">
                Наприклад, можна змінити години через два
                чи три тижні, не змінюючи інші дні.
            </p>

            <label class="field-label" for="schedule-date">
                Обери дату
            </label>

            <input id="schedule-date" v-model="selectedDate" type="date" :min="today" class="date-input"
                @change="loadDateSchedule" />

            <p class="selected-day" v-if="selectedDate">
                {{ selectedWeekday }}, {{ formatDate(selectedDate) }}
                <span v-if="hasOverride">· Індивідуальний графік</span>
                <span v-else-if="effectiveSource === 'unset'">· Не налаштовано</span>
                <span v-else>· Звичайний графік</span>
            </p>

            <label class="day-off-option">
                <input v-model="isDayOff" type="checkbox" @change="errorMessage = ''; successMessage = ''" />
                Зробити цей день вихідним
            </label>

            <div v-if="!isDayOff" class="intervals-section">
                <h4>Робочі інтервали</h4>

                <div v-for="(interval, index) in intervals" :key="index" class="interval-row">
                    <label>
                        Початок
                        <input v-model="interval.start" type="time" @input="errorMessage = ''; successMessage = ''" />
                    </label>

                    <label>
                        Кінець
                        <input v-model="interval.end" type="time" @input="errorMessage = ''; successMessage = ''" />
                    </label>

                    <button type="button" class="remove-button" @click="removeInterval(index)"
                        :aria-label="`Видалити інтервал ${index + 1}`">
                        <i class="fa-solid fa-trash"></i>
                    </button>
                </div>

                <button type="button" class="outline-button" @click="addInterval">
                    <i class="fa-solid fa-plus"></i>
                    Додати інтервал
                </button>
            </div>

            <p v-if="errorMessage" class="error-message" role="alert">
                {{ errorMessage }}
            </p>

            <p v-if="successMessage" class="success-message" role="status">
                {{ successMessage }}
            </p>

            <div class="schedule-actions">
                <button type="button" class="save-button" @click="saveDateSchedule" :disabled="busy">
                    Зберегти графік дати
                </button>

                <button v-if="hasOverride" type="button" class="outline-button"
                    @click="resetDateScheduleForSelectedDate" :disabled="busy">
                    Відновити звичайний графік
                </button>
            </div>
        </div>

        <div v-if="savedDates.length" class="schedule-block">
            <h3>Переглянуті або змінені дати</h3>
            <p class="hint">Дати, які ви переглядали або змінювали під час поточного сеансу.</p>

            <div v-for="date in savedDates" :key="date" class="override-row">
                <div>
                    <strong>{{ formatDate(date) }}</strong>
                    <p>{{ formatIntervals(dateOverrides[date]) }}</p>
                </div>

                <button type="button" class="outline-button" @click="chooseSavedDate(date)">
                    Переглянути
                </button>
            </div>
        </div>

    </section>
</template>

<style scoped>
.master-schedule {
    color: #460233;
}

.section-label {
    color: #b33791;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 2px;
}

.section-heading h2 {
    margin: 10px 0;
    font-family: Georgia, serif;
    font-size: 28px;
}

.section-heading p,
.hint {
    color: #76556c;
    line-height: 1.7;
}

.schedule-block {
    margin-top: 28px;
    padding: 24px;
    border: 1px solid #f7e1f7;
    border-radius: 16px;
    background: #fff;
}

.schedule-block h3 {
    margin-bottom: 20px;
    color: #460233;
    font-size: 19px;
}

.weekly-list {
    display: grid;
    gap: 0;
}

.weekly-row,
.override-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 12px;
    padding: 14px 0;
    border-bottom: 1px solid #f7e1f7;
}

.weekly-row:last-child,
.override-row:last-child {
    border-bottom: none;
}

.weekly-row strong,
.override-row strong {
    color: #460233;
}

.weekly-row span,
.override-row p {
    color: #76556c;
    font-size: 14px;
}

.override-row p {
    margin: 5px 0 0;
}

.field-label {
    display: block;
    margin: 20px 0 10px;
    font-weight: 600;
}

.date-input,
.interval-row input {
    padding: 11px;
    border: 1px solid #e5cddb;
    border-radius: 10px;
    background: white;
    color: #460233;
}

.date-input {
    width: 100%;
    max-width: 300px;
}

.selected-day {
    margin: 14px 0;
    color: #76556c;
    font-size: 14px;
}

.selected-day span {
    color: #b33791;
}

.day-off-option {
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 22px 0;
    cursor: pointer;
}

.day-off-option input {
    accent-color: #b33791;
}

.intervals-section h4 {
    font-size: 16px;
    margin-bottom: 15px;
}

.interval-row {
    display: flex;
    align-items: end;
    flex-wrap: wrap;
    gap: 12px;
    margin-bottom: 14px;
}

.interval-row label {
    display: flex;
    flex-direction: column;
    gap: 7px;
    color: #76556c;
    font-size: 13px;
}

.schedule-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    margin-top: 25px;
}

.save-button,
.outline-button,
.remove-button {
    border-radius: 30px;
    padding: 11px 18px;
    font-weight: 600;
    cursor: pointer;
}

.save-button {
    background: #b33791;
    border: 1px solid #b33791;
    color: white;
}

.save-button:hover {
    background: #962878;
}

.outline-button {
    background: white;
    border: 1px solid #b33791;
    color: #b33791;
}

.outline-button:hover {
    background: #f9e9f4;
}

.remove-button {
    border: 1px solid #f1d1dc;
    background: #fff;
    color: #a43f57;
}

.error-message {
    color: #a43f57;
}

.success-message {
    color: #287345;
}


@media (max-width: 576px) {
    .schedule-block {
        padding: 18px;
    }

    .weekly-row {
        align-items: flex-start;
        flex-direction: column;
    }
}
</style>