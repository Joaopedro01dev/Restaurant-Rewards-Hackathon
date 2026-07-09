<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { getErrorMessage, getMyCoupons, getMyOrders } from '../services/api'
import { ensureCurrentUser, logout, useSession } from '../services/session'

const router = useRouter()
const { currentUser } = useSession()

const loading = ref(true)
const errorMessage = ref('')
const orders = ref([])
const myCoupons = ref([])

const profileMemberSince = computed(() => {
  if (!currentUser.value?.created_at) {
    return '-'
  }

  return new Date(currentUser.value.created_at).toLocaleDateString('pt-BR', {
    month: 'long',
    year: 'numeric',
  })
})

const quickActions = [
  { icon: 'CP', title: 'Meus cupons', text: 'Veja cupons ativos e recomendacoes', to: '/cupons' },
  { icon: 'PD', title: 'Fazer pedido', text: 'Abrir o cardapio conectado ao backend', to: '/cardapio' },
]

const pointTips = [
  { icon: 'PZ', title: 'Peca seus pratos favoritos', text: 'Cada pedido soma pontos automaticamente no backend.' },
  { icon: 'CP', title: 'Resgate antes de comprar', text: 'Cupons precisam ser resgatados antes de serem usados no pedido.' },
  { icon: 'IA', title: 'Acompanhe a IA', text: 'A tela de cupons mostra os 3 premios com maior chance de te agradar.' },
]

function formatCurrency(value) {
  return new Intl.NumberFormat('pt-BR', {
    style: 'currency',
    currency: 'BRL',
  }).format(Number(value || 0))
}

function formatDate(value) {
  return value ? new Date(value).toLocaleDateString('pt-BR') : '-'
}

function formatTime(value) {
  return value ? new Date(value).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }) : '-'
}

function getInitials(name) {
  return (name || 'Cliente')
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join('')
}

async function loadProfile() {
  loading.value = true
  errorMessage.value = ''

  try {
    await ensureCurrentUser()
    const [orderResponse, couponResponse] = await Promise.all([getMyOrders(), getMyCoupons()])
    orders.value = orderResponse
    myCoupons.value = couponResponse
  } catch (error) {
    errorMessage.value = getErrorMessage(error, 'Nao foi possivel carregar seu perfil.')
  } finally {
    loading.value = false
  }
}

function handleLogout() {
  logout()
  router.push({ name: 'home' })
}

onMounted(() => {
  loadProfile()
})
</script>

<template>
  <main class="profile-page">
    <section class="profile-shell">
      <header class="profile-topbar">
        <div class="brand-mark">
          <div class="brand-sticker">
            <span class="brand-title">ROSSO</span>
            <span class="brand-subtitle">CUCINA ITALIANA</span>
          </div>
          <span class="spark spark-left">RS</span>
        </div>

        <nav class="main-nav" aria-label="Navegacao principal">
          <RouterLink class="nav-link" to="/">Inicio</RouterLink>
          <RouterLink class="nav-link" to="/cardapio">Cardapio</RouterLink>
          <RouterLink class="nav-link" to="/cupons">Cupons</RouterLink>
        </nav>

        <div class="profile-actions">
          <div class="profile-points-pill">
            <span>Seus pontos</span>
            <strong>{{ currentUser?.points ?? 0 }}</strong>
          </div>
          <button type="button" class="login-nav-button" @click="handleLogout">Sair</button>
        </div>
      </header>

      <section class="profile-hero">
        <p class="profile-kicker">Area do cliente</p>
        <h1>
          <span>Meu</span>
          <span class="profile-title-accent">Perfil</span>
        </h1>
        <p>Veja seu saldo, historico de pedidos e cupons ativos.</p>
      </section>

      <p v-if="loading" class="home-status-message">Carregando perfil...</p>
      <p v-else-if="errorMessage" class="home-status-message home-status-error">
        {{ errorMessage }}
      </p>

      <section v-else class="profile-grid">
        <article class="profile-card profile-summary-card">
          <div class="profile-summary-avatar">
            <div class="profile-summary-burst" />
            <div class="profile-summary-face">{{ getInitials(currentUser?.name) }}</div>
          </div>

          <div class="profile-summary-copy">
            <h2>{{ currentUser?.name }}</h2>
            <p>{{ currentUser?.email }}</p>
            <span>Membro desde: {{ profileMemberSince }}</span>
            <RouterLink class="profile-outline-button profile-link-button" to="/cupons">
              Ver cupons ativos
            </RouterLink>
          </div>

          <div class="profile-summary-points" id="pontos">
            <span>Seus pontos</span>
            <strong>{{ currentUser?.points ?? 0 }}</strong>
            <p>{{ myCoupons.length }} cupons ativos no momento.</p>
          </div>
        </article>

        <article class="profile-card profile-quick-card">
          <h2>Acesso rapido</h2>
          <div class="profile-quick-grid">
            <RouterLink
              v-for="action in quickActions"
              :key="action.title"
              :to="action.to"
              class="profile-quick-item"
            >
              <div class="profile-quick-icon">{{ action.icon }}</div>
              <h3>{{ action.title }}</h3>
              <p>{{ action.text }}</p>
            </RouterLink>
          </div>
        </article>

        <article class="profile-card profile-orders-card" id="pedidos">
          <div class="profile-section-header">
            <h2>Meus ultimos pedidos</h2>
            <span>{{ orders.length }} registros</span>
          </div>

          <p v-if="!orders.length" class="home-status-message">
            Nenhum pedido encontrado. Abra o cardapio e faca o primeiro pedido.
          </p>

          <div v-else class="profile-order-list">
            <article v-for="order in orders" :key="order.id" class="profile-order-item">
              <div class="profile-order-image">
                <span>#{{ order.id }}</span>
              </div>

              <div class="profile-order-copy">
                <h3>{{ order.dish_name }}</h3>
                <p>
                  {{ order.quantity }}x item • {{ order.payment_method }} • {{ order.period }}
                </p>
              </div>

              <div class="profile-order-meta">
                <span>{{ formatDate(order.created_at) }}</span>
                <span>{{ formatTime(order.created_at) }}</span>
              </div>

              <span class="profile-order-status">+{{ order.points_earned }} pts</span>

              <button type="button" class="profile-outline-button profile-order-price">
                {{ formatCurrency(order.final_total) }}
              </button>
            </article>
          </div>
        </article>

        <article class="profile-card profile-tips-card" id="cupons">
          <div class="profile-section-header">
            <h2>Cupons ativos</h2>
            <span>{{ myCoupons.length }}</span>
          </div>

          <p v-if="!myCoupons.length" class="home-status-message">
            Voce ainda nao tem cupons ativos. Resgate um premio na pagina de cupons.
          </p>

          <div v-else class="profile-tip-list">
            <article v-for="coupon in myCoupons" :key="coupon.redemption_id" class="profile-tip-item">
              <div class="profile-tip-icon">CP</div>
              <div>
                <h3>{{ coupon.title }}</h3>
                <p>{{ coupon.reward_type }} • {{ coupon.points_spent }} pontos gastos</p>
              </div>
            </article>
          </div>
        </article>

        <article class="profile-card profile-tips-card">
          <h2>Dicas para ganhar pontos</h2>
          <div class="profile-tip-list">
            <article v-for="tip in pointTips" :key="tip.title" class="profile-tip-item">
              <div class="profile-tip-icon">{{ tip.icon }}</div>
              <div>
                <h3>{{ tip.title }}</h3>
                <p>{{ tip.text }}</p>
              </div>
            </article>
          </div>
        </article>
      </section>
    </section>
  </main>
</template>
