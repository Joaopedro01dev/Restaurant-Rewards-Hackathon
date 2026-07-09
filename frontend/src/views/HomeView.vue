<script setup>
import { RouterLink } from 'vue-router'
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import {
  ensureCurrentUser,
  loginWithCredentials,
  logout,
  MOCK_ADMIN_EMAIL,
  MOCK_ADMIN_PASSWORD,
  MOCK_USER_EMAIL,
  MOCK_USER_PASSWORD,
  useSession,
} from '../services/session'

const categories = [
  { icon: 'PZ', label: 'Pizzas' },
  { icon: 'MS', label: 'Massas' },
  { icon: 'SL', label: 'Saladas' },
  { icon: 'SB', label: 'Sobremesas' },
  { icon: 'BB', label: 'Bebidas' },
]

const featuredDishes = [
  { title: 'Pizza Margherita', price: 'R$ 54,90', imageLabel: 'Espaco da imagem da pizza' },
  { title: 'Carbonara', price: 'R$ 42,90', imageLabel: 'Espaco da imagem da massa' },
  { title: 'Tiramisu', price: 'R$ 24,90', imageLabel: 'Espaco da imagem da sobremesa' },
]

const serviceItems = [
  { icon: 'DL', title: 'Entrega Rapida', text: 'Receba em casa com rapidez e seguranca.' },
  {
    icon: 'FR',
    title: 'Ingredientes Frescos',
    text: 'Selecionamos os melhores ingredientes todos os dias.',
  },
  { icon: 'PG', title: 'Pagamento Seguro', text: 'Seus dados protegidos em todas as compras.' },
  { icon: 'AT', title: 'Atendimento', text: 'Fale conosco sempre que precisar.' },
]

const loginPanelOpen = ref(false)
const email = ref('')
const password = ref('')
const rememberMe = ref(false)
const loginLoading = ref(false)
const errorMessage = ref('')
const tokenReceived = ref(false)
const loginEmailInput = ref(null)
const { currentUser: user, isAdmin, isLoggedIn } = useSession()

function formatDate(date) {
  if (!date) {
    return '-'
  }

  return new Date(date).toLocaleString('pt-BR')
}

async function fetchCurrentUser() {
  try {
    await ensureCurrentUser()
  } catch (error) {
    console.error(error)
  }
}

async function openLoginPanel() {
  loginPanelOpen.value = true
  errorMessage.value = ''
  tokenReceived.value = false
  await nextTick()
  loginEmailInput.value?.focus()
}

function closeLoginPanel() {
  loginPanelOpen.value = false
  errorMessage.value = ''
  tokenReceived.value = false
}

function handleEscape(event) {
  if (event.key === 'Escape' && loginPanelOpen.value) {
    closeLoginPanel()
  }
}

async function login() {
  const trimmedEmail = email.value.trim()

  errorMessage.value = ''
  tokenReceived.value = false

  if (trimmedEmail === '' || password.value === '') {
    errorMessage.value = 'Preencha email e senha.'
    return
  }

  loginLoading.value = true

  try {
    await loginWithCredentials({
      email: trimmedEmail,
      password: password.value,
    })
    tokenReceived.value = true
    closeLoginPanel()
  } catch (error) {
    errorMessage.value = 'Nao foi possivel fazer login.'
    console.error(error)
  } finally {
    loginLoading.value = false
  }
}

function handleLogout() {
  logout()
}

onMounted(() => {
  fetchCurrentUser()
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
          <span class="spark spark-left">✦</span>
        </div>

        <nav class="main-nav" aria-label="Navegacao principal">
          <a class="nav-link nav-link-active" href="#inicio">Inicio</a>
          <RouterLink class="nav-link" to="/cardapio">cárdapio </RouterLink>

          <RouterLink class="nav-link" to="/cupons">cupons</RouterLink>
          <RouterLink class="nav-link" to="/ranking">Ranking</RouterLink>
        </nav>

        <div class="topbar-actions">
          <div v-if="isLoggedIn && user" class="topbar-user-card">
            <span>{{ user.email }}</span>
            <small>{{ formatDate(user.created_at) }}</small>
          </div>
          <RouterLink v-if="isAdmin" class="login-nav-button admin-nav-link" to="/admin">
            Painel ADM
          </RouterLink>
          <RouterLink
            v-else-if="isLoggedIn"
            class="login-nav-button admin-nav-link"
            to="/perfil"
          >
            Perfil
          </RouterLink>
          <button
            v-if="!isLoggedIn"
            class="login-nav-button"
            type="button"
            @click="openLoginPanel"
          >
            Login
          </button>
          <button v-if="isLoggedIn" class="login-nav-button" type="button" @click="handleLogout">
            Sair
          </button>
          <button class="reserve-button" type="button" @click="openLoginPanel">
            Reservar mesa →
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
               
                <p>Faça login para continuar</p>
              </div>

              <form class="navbar-login-form" @submit.prevent="login">
                <label class="navbar-login-field">
                  <span class="navbar-login-field-icon">◯</span>
                  <input
                    ref="loginEmailInput"
                    v-model="email"
                    type="email"
                    placeholder="E-mail ou telefone"
                  />
                </label>

                <label class="navbar-login-field">
                  <span class="navbar-login-field-icon">⌂</span>
                  <input v-model="password" type="password" placeholder="Senha" />
                  <span class="navbar-login-field-icon navbar-login-field-icon-right">◔</span>
                </label>

                <div class="navbar-login-meta">
                  <label class="navbar-login-remember">
                    <input v-model="rememberMe" type="checkbox" />
                    <span>Lembrar-me</span>
                  </label>

                  <a class="navbar-login-forgot" href="/">Esqueceu sua senha?</a>
                </div>

                <button type="submit" class="navbar-login-submit" :disabled="loginLoading">
                  {{ loginLoading ? 'Entrando...' : 'Entrar' }}
                </button>
              </form>

              <p v-if="errorMessage" class="navbar-login-status navbar-login-status-error">
                {{ errorMessage }}
              </p>
              <p v-if="tokenReceived" class="navbar-login-status">Login realizado com sucesso.</p>
              <p class="navbar-login-status">
                Admin mock: <strong>{{ MOCK_ADMIN_EMAIL }}</strong> / senha:
                <strong>{{ MOCK_ADMIN_PASSWORD }}</strong>
              </p>
              <p class="navbar-login-status">
                User mock: <strong>{{ MOCK_USER_EMAIL }}</strong> / senha:
                <strong>{{ MOCK_USER_PASSWORD }}</strong>
              </p>

              <div class="navbar-login-divider">
                <span>ou</span>
              </div>

              <div class="navbar-login-socials">
                <button class="navbar-login-social" type="button">
                  <span class="navbar-login-social-icon">G</span>
                  <span>Entrar com Google</span>
                </button>
                <button class="navbar-login-social" type="button">
                  <span class="navbar-login-social-icon">A</span>
                  <span>Entrar com Apple</span>
                </button>
              </div>

              <p class="navbar-login-register">
                Ainda não tem uma conta?
                <a class="navbar-login-register-link" href="/">Cadastre-se</a>
              </p>
            </section>
          </section>
        </div>
      </transition>

      <section id="inicio" class="hero-grid">
        <div class="hero-copy">
          <span class="hero-doodle hero-doodle-left">❛❛</span>
          <h1 class="hero-title">
            <span>Tradição</span>
            <span>Que Se Sente.</span>
            <span class="hero-title-accent">Sabor Que</span>
            <span class="hero-title-accent">Fica.</span>
          </h1>
          <span class="hero-doodle hero-doodle-right">❛❛</span>

          <p class="hero-text">
            Ingredientes selecionados, receitas artesanais e todo o carinho da cozinha
            italiana para criar momentos inesqueciveis.
          </p>

          <div class="hero-actions">
            <RouterLink class="cta-button" to="/cardapio">Ver cárdapio →</RouterLink>
            <a class="story-link" href="#sobre">Conheca nossa historia ✦</a>
          </div>
        </div>

        <div class="hero-art">
          <div class="hero-splash" />
          <div class="hero-placeholder">
            <span class="placeholder-tag">Espaco da ilustracao principal</span>
          </div>
          <div class="speech-bubble">
            <span>Feito</span>
            <span>com <strong>amor</strong></span>
            <span class="bubble-heart">♥</span>
          </div>
          <span class="floating-star star-top">☆</span>
          <span class="floating-star star-bottom">☆</span>
          <span class="hero-arrow">➝</span>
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
              <span class="promo-burst-top">Promo da</span>
              <strong class="promo-burst-bottom">Semana!</strong>
            </div>

            <div class="promo-content">
              <div class="promo-copy">
                <h3>Combo Familia</h3>
                <p>2 pizzas grandes + 1 refri 2L</p>
              </div>

              <div class="promo-price">
                <span>R$</span>
                <strong>89,90</strong>
              </div>

              <button class="promo-buy" type="button">Peca agora →</button>
            </div>

            <div class="promo-image-slot">
              <span>Espaco das imagens do combo</span>
            </div>
          </article>
        </div>

        <div class="featured-column">
          <div class="featured-header">
            <div class="section-heading">
              <span class="section-kicker">Destaques</span>
              <h2>Do chef</h2>
            </div>

            <a class="view-all-link" href="#galeria">Ver todos →</a>
          </div>

          <div class="product-grid">
            <article v-for="dish in featuredDishes" :key="dish.title" class="product-card">
              <button class="favorite-badge" type="button" aria-label="Favoritar prato">♥</button>
              <div class="product-image-slot">
                <span>{{ dish.imageLabel }}</span>
              </div>
              <div class="product-copy">
                <h3>{{ dish.title }}</h3>
                <div class="product-footer">
                  <span class="product-price">{{ dish.price }}</span>
                  <button class="add-button" type="button" aria-label="Adicionar item">+</button>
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
