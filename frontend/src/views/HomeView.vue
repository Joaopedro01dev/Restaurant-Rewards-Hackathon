<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { getDishes, getErrorMessage, getRecommendations } from '../services/api'
import { withDishImage } from '../services/dishImages'
import { ensureCurrentUser, loginWithCredentials, logout, useSession } from '../services/session'
import meninaImage from '../../comidas/menina.png'

const route = useRoute()
const router = useRouter()
const { currentUser, isAdmin, isCustomer, isLoggedIn } = useSession()

const categories = [
  { icon: 'PZ', label: 'Pizzas' },
  { icon: 'MS', label: 'Massas' },
  { icon: 'SL', label: 'Saladas' },
  { icon: 'SB', label: 'Sobremesas' },
  { icon: 'BB', label: 'Bebidas' },
]

const serviceItems = [
  { icon: 'DL', title: 'Entrega Rapida', text: 'Receba em casa com rapidez e seguranca.' },
  { icon: 'FR', title: 'Ingredientes Frescos', text: 'Selecionamos os melhores ingredientes todos os dias.' },
  { icon: 'PG', title: 'Pagamento Seguro', text: 'Seus dados protegidos em todas as compras.' },
  { icon: 'AT', title: 'Atendimento', text: 'Fale conosco sempre que precisar.' },
]

const loginPanelOpen = ref(false)
const loginEmail = ref('')
const loginPassword = ref('')
const loginLoading = ref(false)
const loginError = ref('')
const featuredDishes = ref([])
const featuredLoading = ref(false)
const featuredMessage = ref('')
const dashboardLoading = ref(false)
const dashboardError = ref('')
const dashboardEmpty = ref('')
const recommendations = ref([])
const loginEmailInput = ref(null)

const dashboardRecommendations = computed(() => recommendations.value.slice(0, 3))

function formatDate(date) {
  return date ? new Date(date).toLocaleDateString('pt-BR') : '-'
}

function formatCurrency(value) {
  return new Intl.NumberFormat('pt-BR', {
    style: 'currency',
    currency: 'BRL',
  }).format(Number(value || 0))
}

function formatRewardType(type) {
  const labels = {
    free_delivery: 'Entrega gratis',
    free_drink: 'Bebida gratis',
    free_dessert: 'Sobremesa gratis',
    free_side_dish: 'Acompanhamento gratis',
    combo_upgrade: 'Upgrade de combo',
    discount_5_percent: 'Desconto 5%',
    discount_10_percent: 'Desconto 10%',
    discount_25_percent: 'Desconto 25%',
  }

  return labels[type] || type
}

function formatProbability(value) {
  return `${Math.round(Number(value || 0) * 100)}%`
}

async function loadFeaturedDishes() {
  if (!isLoggedIn.value) {
    featuredDishes.value = []
    featuredMessage.value = 'Faca login para ver os pratos carregados pelo backend.'
    featuredLoading.value = false
    return
  }

  featuredLoading.value = true
  featuredMessage.value = ''

  try {
    const dishes = await getDishes()
    featuredDishes.value = dishes.map(withDishImage).slice(0, 3)
  } catch (error) {
    featuredDishes.value = []

    if (error?.status !== 401) {
      featuredMessage.value = getErrorMessage(error, 'Nao foi possivel carregar os pratos.')
    }
  } finally {
    featuredLoading.value = false
  }
}

async function loadRecommendations() {
  if (!isCustomer.value) {
    recommendations.value = []
    dashboardError.value = ''
    dashboardEmpty.value = ''
    return
  }

  dashboardLoading.value = true
  dashboardError.value = ''
  dashboardEmpty.value = ''

  try {
    const response = await getRecommendations()
    recommendations.value = response.ranked_rewards || []

    if (!recommendations.value.length) {
      dashboardEmpty.value = 'Nenhuma recomendacao disponivel ainda.'
    }
  } catch (error) {
    recommendations.value = []

    if (error?.status === 404) {
      dashboardEmpty.value = 'No recommendations yet. Place an order first.'
      return
    }

    dashboardError.value = getErrorMessage(error, 'Nao foi possivel carregar as recomendacoes.')
  } finally {
    dashboardLoading.value = false
  }
}

async function loadSessionData() {
  try {
    await ensureCurrentUser()
  } catch (error) {
    console.error(error)
  }

  await Promise.all([loadFeaturedDishes(), loadRecommendations()])
}

async function openLoginPanel() {
  loginPanelOpen.value = true
  loginError.value = ''
  await nextTick()
  loginEmailInput.value?.focus()
}

function closeLoginPanel() {
  loginPanelOpen.value = false
  loginError.value = ''
}

function handleEscape(event) {
  if (event.key === 'Escape' && loginPanelOpen.value) {
    closeLoginPanel()
  }
}

async function submitLogin() {
  loginError.value = ''

  if (loginEmail.value.trim() === '' || loginPassword.value === '') {
    loginError.value = 'Preencha email e senha.'
    return
  }

  loginLoading.value = true

  try {
    await loginWithCredentials({
      email: loginEmail.value.trim(),
      password: loginPassword.value,
    })

    closeLoginPanel()
    await loadRecommendations()
    router.replace({ name: 'home' })
  } catch (error) {
    loginError.value = getErrorMessage(error, 'Nao foi possivel fazer login.')
  } finally {
    loginLoading.value = false
  }
}

function handleLogout() {
  logout()
  recommendations.value = []
  dashboardEmpty.value = ''
  dashboardError.value = ''
  router.push({ name: 'home' })
}

function handleReserveClick() {
  if (isCustomer.value) {
    router.push({ name: 'cardapio' })
    return
  }

  openLoginPanel()
}

watch(
  () => [route.query.auth, route.query.expired],
  async ([authQuery, expiredQuery]) => {
    if (authQuery === 'login') {
      if (expiredQuery === '1') {
        loginError.value = 'Your session expired. Please log in again.'
      }

      await openLoginPanel()
    }
  },
  { immediate: true },
)

onMounted(() => {
  loadSessionData()
  window.addEventListener('keydown', handleEscape)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', handleEscape)
})
</script>

<template>
  <main class="rosso-page">
    <section class="rosso-shell">
      <header class="topbar">
        <div class="brand-mark">
          <div class="brand-sticker">
            <span class="brand-title">ROSSO</span>
            <span class="brand-subtitle">CUCINA ITALIANA</span>
          </div>
          <span class="spark spark-left">*</span>
        </div>

        <nav class="main-nav" aria-label="Navegacao principal">
          <a class="nav-link nav-link-active" href="#inicio">Inicio</a>
          <RouterLink class="nav-link" to="/cardapio">Cardapio</RouterLink>
          <RouterLink v-if="!isAdmin" class="nav-link" to="/cupons">Cupons</RouterLink>
          <RouterLink v-if="isAdmin" class="nav-link" to="/ranking">Ranking</RouterLink>
        </nav>

        <div class="topbar-actions">
          <div v-if="isLoggedIn && currentUser" class="topbar-user-card">
            <span>{{ currentUser.email }}</span>
            <small>
              {{ isCustomer ? `${currentUser.points} pontos` : `Desde ${formatDate(currentUser.created_at)}` }}
            </small>
          </div>
          <RouterLink v-if="isAdmin" class="login-nav-button admin-nav-link" to="/admin">
            Painel ADM
          </RouterLink>
          <RouterLink v-else-if="isLoggedIn" class="login-nav-button admin-nav-link" to="/perfil">
            Perfil
          </RouterLink>
          <button v-if="!isLoggedIn" class="login-nav-button" type="button" @click="openLoginPanel">
            Login
          </button>
          <button v-if="isLoggedIn" class="login-nav-button" type="button" @click="handleLogout">
            Sair
          </button>
          <button class="reserve-button" type="button" @click="handleReserveClick">
            Pedir agora
          </button>
        </div>
      </header>

      <transition name="login-overlay-fade">
        <div v-if="loginPanelOpen" class="login-overlay" @click="closeLoginPanel">
          <section class="navbar-login-panel" @click.stop>
            <section class="navbar-login-copy">
              <button class="navbar-login-close" type="button" @click="closeLoginPanel">
                Fechar
              </button>

              <div class="navbar-login-brand">
            
              </div>

              <form class="navbar-login-form" @submit.prevent="submitLogin">
                <label class="navbar-login-field">
                  <span class="navbar-login-field-icon">@</span>
                  <input
                    ref="loginEmailInput"
                    v-model="loginEmail"
                    type="email"
                    placeholder="E-mail"
                  />
                </label>

                <label class="navbar-login-field">
                  <span class="navbar-login-field-icon">*</span>
                  <input v-model="loginPassword" type="password" placeholder="Senha" />
                </label>

                <button type="submit" class="navbar-login-submit" :disabled="loginLoading">
                  {{ loginLoading ? 'Entrando...' : 'Entrar' }}
                </button>
              </form>

              <p v-if="loginError" class="navbar-login-status navbar-login-status-error">
                {{ loginError }}
              </p>

              <div class="navbar-login-demo">
                <p><strong>Admin:</strong> admin@hackathon.local / admin123</p>
                <p><strong>Cliente:</strong> cust0002@demo.local / demo123</p>
              </div>

              <p class="navbar-login-register">
                Ainda nao tem uma conta?
                <RouterLink class="navbar-login-register-link" to="/register" @click="closeLoginPanel">
                  Cadastre-se
                </RouterLink>
              </p>
            </section>
          </section>
        </div>
      </transition>

      <section id="inicio" class="hero-grid">
        <div class="hero-copy">
          <span class="hero-doodle hero-doodle-left">##</span>
          <h1 class="hero-title">
            <span>Tradição</span>
            <span>Que Se Sente.</span>
            <span class="hero-title-accent">Sabor Que</span>
            <span class="hero-title-accent">Fica.</span>
          </h1>
          <span class="hero-doodle hero-doodle-right">##</span>

          <p class="hero-text">
            Ingredientes selecionados, receitas artesanais e agora um programa de fidelidade
            conectado ao seu historico de pedidos.
          </p>

          <div class="hero-actions">
            <RouterLink class="cta-button" to="/cardapio">Ver cardapio</RouterLink>
            <RouterLink v-if="!isLoggedIn" class="story-link" to="/register">
              Criar conta
            </RouterLink>
            <RouterLink v-else-if="isCustomer" class="story-link" to="/cupons">
              Ver meus cupons
            </RouterLink>
          </div>
        </div>

        <div class="hero-art">
          <div class="hero-splash" />
          <div class="hero-placeholder">
            <img class="hero-placeholder-image" :src="meninaImage" alt="Ilustracao principal da Rosso" />
          </div>
          <div class="speech-bubble">
            <span>Cupons</span>
            <span>e <strong>pontos</strong></span>
          </div>
        </div>
      </section>

      <section v-if="isCustomer" class="home-dashboard-card">
        <div class="home-dashboard-head">
          <div>
            <p class="section-kicker">Dashboard</p>
            <h2>Seu programa de fidelidade</h2>
          </div>
          <div class="home-dashboard-points">
            <span>Pontos atuais</span>
            <strong>{{ currentUser?.points ?? 0 }}</strong>
          </div>
        </div>

        <p v-if="dashboardLoading" class="home-status-message">Carregando recomendacoes...</p>
        <p v-else-if="dashboardError" class="home-status-message home-status-error">
          {{ dashboardError }}
        </p>
        <p v-else-if="dashboardEmpty" class="home-status-message">
          {{ dashboardEmpty }}
        </p>

        <div v-else class="home-recommend-grid">
          <article
            v-for="reward in dashboardRecommendations"
            :key="`${reward.reward_type}-${reward.coupon_id}`"
            class="home-recommend-card"
          >
            <small>{{ formatRewardType(reward.reward_type) }}</small>
            <h3>{{ reward.title }}</h3>
            <p>Status: {{ reward.status }}</p>
            <div class="home-recommend-meta">
              <span>{{ reward.points_required }} pontos</span>
              <strong>{{ formatProbability(reward.probability) }}</strong>
            </div>
          </article>
        </div>
      </section>

      <section id="cardapio" class="showcase-grid">
        <div class="menu-column">
          <div class="section-heading">
            <span class="section-kicker">Explore nosso</span>
            <h2>Cardapio</h2>
          </div>

          <div class="category-row">
            <article v-for="category in categories" :key="category.label" class="category-card">
              <div class="category-icon">{{ category.icon }}</div>
              <h3>{{ category.label }}</h3>
            </article>
          </div>

          <article class="promo-banner">
            <div class="promo-burst">
              <span class="promo-burst-top">Fidelidade</span>
              <strong class="promo-burst-bottom">ligada!</strong>
            </div>

            <div class="promo-content">
              <div class="promo-copy">
                <h3>Peça, ganhe pontos e troque por recompensas</h3>
              </div>

              <div class="promo-price">
                <strong>Top 3</strong>
              </div>

              <RouterLink class="promo-buy" to="/cupons">Ver recomendacoes</RouterLink>
            </div>
          </article>
        </div>

        <div class="featured-column">
          <div class="featured-header">
            <div class="section-heading">
              <span class="section-kicker">Destaques</span>
              <h2>Do Chefe</h2>
            </div>

            <RouterLink class="view-all-link" to="/cardapio">Ver todos</RouterLink>
          </div>

          <p v-if="featuredLoading" class="home-status-message">Carregando pratos...</p>
          <p v-else-if="featuredMessage" class="home-status-message">
            {{ featuredMessage }}
          </p>
          <div v-else class="product-grid">
            <article v-for="dish in featuredDishes" :key="dish.id" class="product-card">
              <div class="product-image-slot">
                <img
                  v-if="dish.imageSrc"
                  :src="dish.imageSrc"
                  :alt="dish.imageAlt"
                  class="product-image-photo"
                />
                <span class="product-image-label">{{ dish.category_name || 'Prato' }}</span>
              </div>
              <div class="product-copy">
                <h3>{{ dish.name }}</h3>
                <div class="product-footer">
                  <span class="product-price">{{ formatCurrency(dish.price) }}</span>
                  <RouterLink class="add-button" to="/cardapio">+</RouterLink>
                </div>
              </div>
            </article>
          </div>
        </div>
      </section>

      <section id="sobre" class="service-strip">
        <article v-for="item in serviceItems" :key="item.title" class="service-card">
          <div class="service-icon">{{ item.icon }}</div>
          <div class="service-copy">
            <h3>{{ item.title }}</h3>
            <p>{{ item.text }}</p>
          </div>
        </article>
      </section>
    </section>
  </main>
</template>
