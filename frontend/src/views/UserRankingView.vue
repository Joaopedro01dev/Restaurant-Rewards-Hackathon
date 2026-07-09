<script setup>
import { RouterLink, useRouter } from 'vue-router'
import { logout } from '../services/session'

const router = useRouter()

const rankingEntries = [
  {
    position: 1,
    name: 'Lucas Martins',
    memberSince: 'Jan/2024',
    points: '2.850',
    badge: 'Campeao',
    tone: 'champion',
    initials: 'LM',
  },
  {
    position: 2,
    name: 'Juliana Carvalho',
    memberSince: 'Mar/2024',
    points: '2.150',
    badge: 'Vice-campea',
    tone: 'silver',
    initials: 'JC',
  },
  {
    position: 3,
    name: 'Rafael Oliveira',
    memberSince: 'Fev/2024',
    points: '1.980',
    badge: '3o lugar',
    tone: 'bronze',
    initials: 'RO',
  },
  {
    position: 4,
    name: 'Mariana Santos',
    memberSince: 'Abr/2024',
    points: '1.650',
    badge: '',
    tone: 'default',
    initials: 'MS',
  },
  {
    position: 5,
    name: 'Bruno Almeida',
    memberSince: 'Mai/2024',
    points: '1.420',
    badge: '',
    tone: 'default',
    initials: 'BA',
  },
]

function handleLogout() {
  logout()
  router.push({ name: 'home' })
}
</script>

<template>
  <main class="profile-page">
    <section class="profile-shell ranking-shell">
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
          <RouterLink class="nav-link" to="/cupons">Cupons</RouterLink>
          <RouterLink class="nav-link nav-link-active" to="/ranking">Ranking</RouterLink>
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

      <section class="profile-hero ranking-hero">
        <p class="profile-kicker">Area do cliente</p>
        <h1>Ranking</h1>
        <p>Os clientes que mais acumulam pontos!</p>
      </section>

      <section class="profile-card ranking-card">
        <div class="ranking-card-header">
          <div>
            <h2>Top 5 clientes</h2>
            <p>Veja quem sao os clientes que mais acumulam pontos na Rosso!</p>
          </div>
          <div class="ranking-trophy-art">
            <div class="ranking-trophy-burst" />
            <div class="ranking-trophy-icon">RK</div>
          </div>
        </div>

        <div class="ranking-list">
          <article
            v-for="entry in rankingEntries"
            :key="entry.position"
            :class="['ranking-item', `ranking-item-${entry.tone}`]"
          >
            <div class="ranking-position">{{ entry.position }}</div>

            <div class="ranking-avatar-wrap">
              <div class="ranking-avatar-burst" />
              <div class="ranking-avatar">{{ entry.initials }}</div>
            </div>

            <div class="ranking-user-copy">
              <h3>{{ entry.name }}</h3>
              <p>Membro desde: {{ entry.memberSince }}</p>
            </div>

            <div class="ranking-points">
              <strong>{{ entry.points }}</strong>
              <span>pontos</span>
            </div>

            <div v-if="entry.badge" :class="['ranking-badge', `ranking-badge-${entry.tone}`]">
              {{ entry.badge }}
            </div>
          </article>
        </div>
      </section>

      <section class="profile-card ranking-banner">
        <div class="ranking-banner-icon">PT</div>
        <div class="ranking-banner-copy">
          <h2>Acumule pontos e suba no ranking!</h2>
          <p>
            Peca seus pratos favoritos, troque por cupons e seja um dos maiores pontuadores da
            Rosso!
          </p>
        </div>
      </section>
    </section>
  </main>
</template>
