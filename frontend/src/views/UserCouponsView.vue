<script setup>
import { RouterLink, useRouter } from 'vue-router'
import { logout } from '../services/session'

const router = useRouter()

const recommendedCoupons = [
  {
    icon: 'PZ',
    title: '10% OFF',
    accent: 'Em pizzas',
    text: 'Perfeito para quem ama nossas pizzas artesanais!',
    points: 500,
  },
  {
    icon: 'MS',
    title: '15% OFF',
    accent: 'Em massas',
    text: 'Nossas massas ainda mais especiais para voce!',
    points: 600,
  },
  {
    icon: 'BB',
    title: 'Bebida',
    accent: 'Gratis',
    text: 'Ganhe uma bebida na compra de qualquer prato!',
    points: 400,
  },
]

const couponTabs = [
  { label: 'Disponiveis', count: 3, active: true },
  { label: 'Em uso', count: 0, active: false },
  { label: 'Utilizados', count: 2, active: false },
]

const availableCoupons = [
  {
    icon: '%',
    title: '10% OFF',
    accent: 'Em pizzas',
    description: 'Desconto valido em qualquer pizza do nosso cardapio.',
    validity: '31/07/2025',
    points: 500,
  },
  {
    icon: 'CP',
    title: 'Bebida',
    accent: 'Gratis',
    description: 'Ganhe uma bebida na compra de qualquer prato.',
    validity: '25/07/2025',
    points: 400,
  },
  {
    icon: '15%',
    title: '15% OFF',
    accent: 'Em massas',
    description: 'Desconto valido em todas as massas do cardapio.',
    validity: '10/08/2025',
    points: 600,
  },
]

function handleLogout() {
  logout()
  router.push({ name: 'home' })
}
</script>

<template>
  <main class="profile-page">
    <section class="profile-shell coupons-shell">
      <header class="profile-topbar">
        <div class="brand-mark">
          <div class="brand-sticker">
            <span class="brand-title">ROSSO</span>
            <span class="brand-subtitle">CUCINA ITALIANA</span>
          </div>
        </div>

        <nav class="main-nav" aria-label="Navegacao principal">
          <RouterLink class="nav-link" to="/">Inicio</RouterLink>
          <RouterLink class="nav-link" to="/cardapio">Cardapio</RouterLink>
          <RouterLink class="nav-link nav-link-active" to="/cupons">Cupons</RouterLink>
          <RouterLink class="nav-link" to="/ranking">Ranking</RouterLink>
        </nav>

        <div class="profile-actions">
          <div class="profile-points-pill">
            <span>Seus pontos</span>
            <strong>1.250</strong>
          </div>
          <RouterLink class="login-nav-button menu-login-link" to="/perfil">Perfil</RouterLink>
          <button type="button" class="login-nav-button" @click="handleLogout">Sair</button>
        </div>
      </header>

      <section class="profile-hero coupons-hero">
        <p class="profile-kicker">Area do cliente</p>
        <h1>
          <span>Meus</span>
          <span class="profile-title-accent">Cupons</span>
        </h1>
        <p>Troque seus pontos por descontos deliciosos!</p>
      </section>

      <section class="profile-card coupons-highlight-card">
        <div class="coupons-highlight-copy">
          <div class="coupons-highlight-head">
            <h2>Recomendados para voce</h2>
            <span class="coupons-ia-badge">IA</span>
          </div>
          <p>Nossa IA analisou seu historico e selecionou os 3 cupons que combinam com voce!</p>
        </div>

        <div class="coupons-highlight-figure">
          <div class="coupons-highlight-burst" />
          <div class="coupons-highlight-avatar">CP</div>
        </div>

        <div class="coupons-recommend-grid">
          <article
            v-for="coupon in recommendedCoupons"
            :key="`${coupon.title}-${coupon.accent}`"
            class="coupons-recommend-card"
          >
            <div class="coupons-recommend-icon">{{ coupon.icon }}</div>
            <div class="coupons-recommend-copy">
              <h3>{{ coupon.title }}</h3>
              <strong>{{ coupon.accent }}</strong>
              <p>{{ coupon.text }}</p>
            </div>
            <div class="coupons-recommend-side">
              <div class="coupons-points-box">
                <span>{{ coupon.points }}</span>
                <small>pontos</small>
              </div>
              <button type="button" class="coupons-redeem-button">Trocar</button>
            </div>
          </article>
        </div>

        <button type="button" class="coupons-see-all-button">Ver todos os cupons disponiveis</button>
      </section>

      <section class="profile-card coupons-list-card" id="seus-cupons">
        <div class="coupons-list-header">
          <div>
            <h2>Seus cupons</h2>
            <p>Cupons que voce ja desbloqueou ou tem disponiveis.</p>
          </div>

          <div class="coupons-tabs">
            <button
              v-for="tab in couponTabs"
              :key="tab.label"
              :class="['coupons-tab', { 'coupons-tab-active': tab.active }]"
              type="button"
            >
              <span>{{ tab.label }}</span>
              <strong>{{ tab.count }}</strong>
            </button>
          </div>
        </div>

        <div class="coupons-user-list">
          <article
            v-for="coupon in availableCoupons"
            :key="`${coupon.title}-${coupon.validity}`"
            class="coupons-user-item"
          >
            <div class="coupons-user-ticket">
              <span>{{ coupon.icon }}</span>
            </div>

            <div class="coupons-user-title">
              <h3>{{ coupon.title }}</h3>
              <strong>{{ coupon.accent }}</strong>
            </div>

            <p class="coupons-user-description">{{ coupon.description }}</p>

            <div class="coupons-user-meta">
              <span>Valido ate:</span>
              <strong>{{ coupon.validity }}</strong>
            </div>

            <div class="coupons-user-meta">
              <span>Custo:</span>
              <strong>{{ coupon.points }} pontos</strong>
            </div>

            <button type="button" class="profile-outline-button coupons-details-button">
              Ver detalhes
            </button>
          </article>
        </div>
      </section>
    </section>
  </main>
</template>
