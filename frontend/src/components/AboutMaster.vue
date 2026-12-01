<script setup>
import { onMounted, ref, computed } from 'vue'
import { getMasterProfile } from '../services/api'

const master = ref(null)
const loading = ref(true)
const error = ref('')

const fullName = computed(() =>
    [master.value?.name, master.value?.last_name].filter(Boolean).join(' ')
)

async function loadProfile() {
    loading.value = true
    error.value = ''
    try {
        master.value = await getMasterProfile()
    } catch (err) {
        master.value = null
        if (err.status !== 404) {
            error.value = err.message || 'Не вдалося завантажити профіль майстра.'
        }
    } finally {
        loading.value = false
    }
}

onMounted(loadProfile)
</script>

<template>
    <section id="about-master" class="about-section">
        <div class="about-container">
            <div class="about-layout">

                <div class="about-photo-wrapper">
                    <img v-if="master?.photo_url" :src="master.photo_url" :alt="`Фото: ${fullName || 'майстер'}`" class="master-photo" />

                    <div v-else class="photo-placeholder">
                        <i class="fa-regular fa-user"></i>
                        <span>Тут буде фото майстра</span>
                    </div>
                </div>

                <div class="about-content">
                    <span class="section-label">
                        ЗНАЙОМСТВО З МАЙСТРОМ
                    </span>

                    <h2>
                        Краса починається
                        <span>з турботи</span>
                    </h2>

                    <p v-if="loading" class="profile-status" role="status">Завантажуємо профіль майстра…</p>
                    <p v-else-if="error" class="profile-status" role="alert">
                        {{ error }}
                        <button type="button" class="profile-retry" @click="loadProfile">Повторити</button>
                    </p>
                    <h3 v-else-if="master">{{ fullName }}</h3>
                    <p v-else class="profile-status">Профіль майстра поки не налаштований.</p>

                    <p v-if="master?.specialization" class="specialization">
                        <i class="fa-solid fa-sparkles"></i>
                        {{ master.specialization }}
                    </p>

                    <p v-if="master?.about" class="description">
                        {{ master.about }}
                    </p>
                    <p v-if="master && master.experience_years != null" class="description">
                        Досвід роботи: {{ master.experience_years }} р.
                    </p>

                    <p class="about-message">
                        Beauty Space — місце, де ти можеш
                        обрати процедуру та присвятити час собі.
                    </p>

                    <RouterLink to="/services" class="about-button">
                        Переглянути послуги
                        <i class="fa-solid fa-arrow-right"></i>
                    </RouterLink>
                </div>

            </div>
        </div>
    </section>
</template>

<style scoped>
.profile-status {
    color: #876F7C;
    margin: 12px 0;
}
.profile-retry {
    margin-left: 10px;
    border: 1px solid #b9829a;
    background: white;
    color: #795466;
    border-radius: 18px;
    padding: 7px 13px;
    cursor: pointer;
}


.about-section {
    padding: 65px 0;
    background: linear-gradient(135deg,
        #FFFAFC 0%,
        #F8EDF2 100%);
}

.about-container {
    width: 100%;
    max-width: 1180px;
    margin: 0 auto;
    padding: 0 20px;
}

.about-layout {
    display: grid;
    grid-template-columns: 0.9fr 1.1fr;
    align-items: center;
    gap: 75px;
}

.about-photo-wrapper {
    width: 100%;
    min-height: 450px;
}

.photo-placeholder,
.master-photo {
    width: 100%;
    height: 450px;
    border-radius: 24px;
}

.photo-placeholder {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 18px;
    background: #F6EAF0;
    border: 1px solid #EEDCE5;
    color: #C18BA3;
}

.photo-placeholder i {
    font-size: 70px;
}

.photo-placeholder span {
    color: #A98B9A;
    font-family: 'Lato', sans-serif;
    font-size: 14px;
}

.master-photo {
    display: block;
    object-fit: cover;
}

.section-label {
    color: #B9829A;
    font-family: 'Lato', sans-serif;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 2px;
}

.about-content h2 {
    margin: 20px 0 25px;
    color: #795466;
    font-family: 'Cormorant Infant', serif;
    font-size: clamp(32px, 4vw, 46px);
    font-weight: 600;
    line-height: 1.2;
}

.about-content h2 span {
    display: block;
    color: #B9829A;
}

.about-content h3 {
    margin-bottom: 8px;
    color: #795466;
    font-family: 'Cormorant Infant', serif;
    font-size: 24px;
    font-weight: 600;
}

.specialization {
    color: #B9829A;
    font-family: 'Lato', sans-serif;
    font-size: 15px;
    font-weight: 600;
}

.specialization i {
    margin-right: 8px;
}

.description,
.about-message {
    color: #876F7C;
    font-family: 'Lato', sans-serif;
    font-size: 16px;
    line-height: 1.9;
}

.description {
    margin-top: 25px;
}

.about-message {
    margin-bottom: 30px;
}

.about-button {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 12px;
    padding: 14px 28px;
    background: #C18BA3;
    color: white;
    border-radius: 30px;
    text-decoration: none;
    font-family: 'Lato', sans-serif;
    font-weight: 600;
    transition: background-color 0.2s ease;
}

.about-button:hover {
    background: #A9708C;
    color: white;
}

@media (max-width: 900px) {
    .about-layout {
        grid-template-columns: 1fr;
        gap: 35px;
    }

    .about-photo-wrapper {
        min-height: 350px;
    }

    .photo-placeholder,
    .master-photo {
        height: 350px;
    }

    .about-content {
        order: -1;
    }
}

@media (max-width: 576px) {
    .about-section {
        padding: 55px 0;
    }

    .about-content h2 {
        font-size: 34px;
    }
}

</style>
