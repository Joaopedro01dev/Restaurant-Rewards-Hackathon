import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import CardapioView from '../views/CardapioView.vue'
import AdminView from '../views/AdminView.vue'
import UserProfileView from '../views/UserProfileView.vue'
import UserCouponsView from '../views/UserCouponsView.vue'
import UserRankingView from '../views/UserRankingView.vue'
import { ensureCurrentUser, isAdminUser } from '../services/session'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: HomeView,
    },
    {
      path: '/cardapio',
      name: 'cardapio',
      component: CardapioView,
    },
    {
      path: '/admin',
      name: 'admin',
      component: AdminView,
      meta: {
        requiresAdmin: true,
      },
    },
    {
      path: '/perfil',
      name: 'perfil',
      component: UserProfileView,
      meta: {
        requiresAuth: true,
      },
    },
    {
      path: '/cupons',
      name: 'cupons',
      component: UserCouponsView,
      meta: {
        requiresAuth: true,
      },
    },
    {
      path: '/ranking',
      name: 'ranking',
      component: UserRankingView,
      meta: {
        requiresAuth: true,
      },
    },
  ],
})

router.beforeEach(async (to) => {
  if (!to.meta.requiresAdmin && !to.meta.requiresAuth) {
    return true
  }

  try {
    const user = await ensureCurrentUser()

    if (to.meta.requiresAdmin && isAdminUser(user)) {
      return true
    }

    if (to.meta.requiresAuth && user && !isAdminUser(user)) {
      return true
    }
  } catch (error) {
    console.error(error)
  }

  if (to.meta.requiresAuth || to.meta.requiresAdmin) {
    return { name: 'home' }
  }

  return { name: 'home' }
})

export default router
