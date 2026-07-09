<script setup>
import { computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { logout, useSession } from '../services/session'

const router = useRouter()
const { currentUser } = useSession()

const profileName = computed(() => currentUser.value?.name || 'Joao Silva')
const profileEmail = computed(() => currentUser.value?.email || 'joao.silva@email.com')
const profileMemberSince = computed(() => {
  if (!currentUser.value?.created_at) {
    return 'Maio/2024'
  }

  return new Date(currentUser.value.created_at).toLocaleDateString('pt-BR', {
    month: 'long',
    year: 'numeric',
  })
})

const quickActions = [
  { icon: 'CP', title: 'Meus cupons', text: 'Veja seus cupons disponiveis', to: '/cupons' },
  { icon: 'PD', title: 'Meus pedidos', text: 'Acompanhe seu historico de pedidos', to: '/perfil#pedidos' },
]

const recentOrders = [
  {
    id: '#1234',
    items: 'Pizza Margherita + 2x Refrigerante',
    date: '07/07/2025',
    time: '19:30',
    status: 'Entregue',
    imageClass: 'profile-order-image-pizza',
  },
  {
    id: '#1231',
    items: 'Carbonara + 1x Suco',
    date: '07/07/2025',
    time: '20:15',
    status: 'Entregue',
    imageClass: 'profile-order-image-pasta',
  },
  {
    id: '#1228',
    items: 'Tiramisu',
    date: '03/07/2025',
    time: '18:45',
    status: 'Entregue',
    imageClass: 'profile-order-image-dessert',
  },
]

const pointTips = [
  {
    icon: 'PZ',
    title: 'Peca seus pratos favoritos',
    text: 'A cada pedido voce acumula pontos automaticamente!',
  },
  {
    icon: 'CP',
    title: 'Use cupons e ganhe mais',
    text: 'Alguns cupons te dao bonus de pontos!',
  },
  {
    icon: 'PR',
    title: 'Fique de olho nas promocoes',
    text: 'Promocoes especiais podem te render muitos pontos!',
  },
]

function handleLogout() {
  logout()
  router.push({ name: 'home' })
}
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
          <RouterLink class="nav-link" to="/ranking">Ranking</RouterLink>
        </nav>

        <div class="profile-actions">
          <div class="profile-points-pill">
            <span>Seus pontos</span>
            <strong>1.250</strong>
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
        <p>Gerencie suas informacoes e acompanhe seu historico.</p>
      </section>

      <section class="profile-grid">
        <article class="profile-card profile-summary-card">
          <div class="profile-summary-avatar">
            <div class="profile-summary-burst" />
            <div class="profile-summary-face">JS</div>
          </div>

          <div class="profile-summary-copy">
            <h2>{{ profileName }}</h2>
            <p>{{ profileEmail }}</p>
            <span>Membro desde: {{ profileMemberSince }}</span>
            <button type="button" class="profile-outline-button">Editar perfil</button>
          </div>

          <div class="profile-summary-points" id="pontos">
            <span>Seus pontos</span>
            <strong>1.250</strong>
            <p>Continue pedindo e acumulando pontos!</p>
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
          <h2>Meus ultimos pedidos</h2>
          <div class="profile-order-list">
            <article v-for="order in recentOrders" :key="order.id" class="profile-order-item">
              <div :class="['profile-order-image', order.imageClass]">
                <span>{{ order.id }}</span>
              </div>

              <div class="profile-order-copy">
                <h3>Pedido {{ order.id }}</h3>
                <p>{{ order.items }}</p>
              </div>

              <div class="profile-order-meta">
                <span>{{ order.date }}</span>
                <span>{{ order.time }}</span>
              </div>

              <span class="profile-order-status">{{ order.status }}</span>

              <button type="button" class="profile-outline-button">Ver detalhes</button>
            </article>
          </div>
        </article>

        <article class="profile-card profile-tips-card" id="cupons">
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
