import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import CardapioView from '../views/CardapioView.vue'
import AdminView from '../views/AdminView.vue'
import RegisterView from '../views/RegisterView.vue'
import UserProfileView from '../views/UserProfileView.vue'
import UserCouponsView from '../views/UserCouponsView.vue'
import UserRankingView from '../views/UserRankingView.vue'
import { isAuthenticated } from '../services/api'
import { ensureCurrentUser, isAdminUser, isCustomerUser } from '../services/session'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: HomeView,
    },
    {
      path: '/register',
      name: 'register',
      component: RegisterView,
      meta: {
        guestOnly: true,
      },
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
        requiresUser: true,
      },
    },
    {
      path: '/cupons',
      name: 'cupons',
      component: UserCouponsView,
      meta: {
        requiresUser: true,
      },
    },
    {
      path: '/ranking',
      name: 'ranking',
      component: UserRankingView,
      meta: {
        requiresAdmin: true,
      },
    },
  ],
})

router.beforeEach(async (to) => {
  if (to.meta.guestOnly && isAuthenticated()) {
    return { name: 'home' }
  }

  if (!to.meta.requiresAdmin && !to.meta.requiresUser) {
    return true
  }

  if (!isAuthenticated()) {
    return { name: 'home', query: { auth: 'login' } }
  }

  try {
    const user = await ensureCurrentUser()

    if (!user) {
      return {
        name: 'home',
        query: {
          auth: 'login',
          expired: '1',
        },
      }
    }

    if (to.meta.requiresAdmin && isAdminUser(user)) {
      return true
    }

    if (to.meta.requiresUser && isCustomerUser(user)) {
      return true
    }

    if (to.meta.requiresAdmin) {
      return { name: 'perfil' }
    }

    if (to.meta.requiresUser) {
      return isAdminUser(user) ? { name: 'admin' } : { name: 'home', query: { auth: 'login' } }
    }
  } catch (error) {
    console.error(error)
    return {
      name: 'home',
      query: {
        auth: 'login',
        expired: '1',
      },
    }
  }

  return { name: 'home', query: { auth: 'login' } }
})

export default router
