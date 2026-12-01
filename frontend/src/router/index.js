import { createRouter, createWebHistory } from 'vue-router'
import { loadCurrentUser } from '../services/auth'

import HomeView from '../views/HomeView.vue'
import ServicesView from '../views/ServicesView.vue'

const routes = [
  { path: '/', name: 'home', component: HomeView },
  { path: '/services', name: 'services', component: ServicesView },
  { path: '/booking', name: 'booking', component: () => import('../views/BookingView.vue') },
  { path: '/register', name: 'register', component: () => import('../views/RegisterView.vue'), meta: { guestOnly: true } },
  { path: '/login', name: 'login', component: () => import('../views/LoginView.vue'), meta: { guestOnly: true } },
  { path: '/my-bookings', name: 'my-bookings', component: () => import('../views/MyBookingsView.vue'), meta: { requiresAuth: true, role: 'CLIENT' } },
  { path: '/master', name: 'master-dashboard', component: () => import('../views/MasterDashboardView.vue'), meta: { requiresAuth: true, role: 'MASTER' } },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
})

router.beforeEach(async (to) => {
  if (!to.meta.requiresAuth && !to.meta.guestOnly) return true

  let user = null
  try {
    user = await loadCurrentUser()
  } catch {
  }

  if (to.meta.requiresAuth && !user) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.meta.role && user?.role !== to.meta.role) {
    return { name: user?.role === 'MASTER' ? 'master-dashboard' : 'home' }
  }
  if (to.meta.guestOnly && user) {
    return { name: user.role === 'MASTER' ? 'master-dashboard' : 'my-bookings' }
  }
  return true
})

export default router
