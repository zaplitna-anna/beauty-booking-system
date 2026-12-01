<script setup>
import { onMounted, ref } from 'vue'
import { RouterLink, RouterView, useRouter } from 'vue-router'
import { currentUser, loadCurrentUser, signOut } from './services/auth'

const router = useRouter()
const logoutMessage = ref('')

onMounted(async () => {
  try { await loadCurrentUser() } catch { }
})

async function handleLogout() {
  logoutMessage.value = ''
  try {
    await signOut()
  } catch {
    logoutMessage.value = 'Вихід на цьому пристрої виконано, але сервер не підтвердив завершення сеансу.'
  }
  await router.replace('/')
}
</script>

<template>
  <div class="app-layout">
    <header class="site-header sticky-top">
      <div class="container header-content">
        <RouterLink to="/" class="brand">
          <span class="brand-name">
            Beauty Space
            <small>Твій простір краси</small>
          </span>
        </RouterLink>

        <nav class="main-nav">
          <RouterLink to="/">Головна</RouterLink>
          <RouterLink to="/services">Послуги</RouterLink>
          <RouterLink to="/booking">Записатися</RouterLink>
        </nav>

        <div class="account-actions">
          <template v-if="currentUser">
            <RouterLink :to="currentUser.role === 'MASTER' ? '/master' : '/my-bookings'"
                        class="btn btn-outline-primary rounded-pill px-3">
              {{ currentUser.role === 'MASTER' ? 'Кабінет майстра' : 'Мої записи' }}
            </RouterLink>
            <span class="account-name">{{ currentUser.name }}</span>
            <button type="button" class="btn btn-primary rounded-pill px-3" @click="handleLogout">
              Вийти
            </button>
          </template>
          <template v-else>
            <RouterLink to="/login" class="btn btn-outline-primary rounded-pill px-4">
              Вхід
            </RouterLink>
            <RouterLink to="/register" class="btn btn-primary rounded-pill px-4">
              Реєстрація
            </RouterLink>
          </template>
        </div>
      </div>
    </header>

    <p v-if="logoutMessage" class="text-center text-danger mt-2" role="status">{{ logoutMessage }}</p>

    <main class="page-content">
      <RouterView />
    </main>

    <footer class="site-footer">
      <p>Beauty Space — твій простір краси</p>
    </footer>
  </div>
</template>

<style scoped>
.app-layout {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.site-header {
  background: #fffcfd;
  border-bottom: 1px solid #eedce5;
  box-shadow: 0 2px 12px rgba(121, 84, 102, 0.06);
}

.header-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 20px;
  padding-top: 16px;
  padding-bottom: 16px;
}

.brand {
  display: inline-flex;
  align-items: center;
  text-decoration: none;
}

.brand-name {
  display: flex;
  flex-direction: column;
  color: #795466;
  font-family: 'Parisienne', cursive;
  font-size: 30px;
  font-weight: 400;
  line-height: 1.2;
}

.brand-name small {
  margin-top: 4px;
  color: #b9829a;
  font-family: 'Lato', sans-serif;
  font-size: 10px;
  font-weight: 500;
  letter-spacing: 1.8px;
  text-transform: uppercase;
}

.main-nav,
.account-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 15px;
}

.main-nav a {
  color: #b9829a;
  font-family: 'Lato', sans-serif;
  text-decoration: none;
  font-weight: 500;
}

.main-nav a:hover,
.main-nav a.router-link-exact-active {
  color: #795466;
}

.page-content {
  flex: 1;
}

.site-footer {
  padding: 25px 15px;
  background: #795466;
  text-align: center;
}

.site-footer p {
  margin: 0;
  color: white;
}

@media (max-width: 768px) {
  .header-content {
    flex-direction: column;
    align-items: center;
  }

  .main-nav {
    justify-content: center;
  }
}
</style>
