<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { getErrorMessage, getRanking } from '../services/api'
import { ensureCurrentUser, logout, useSession } from '../services/session'

const router = useRouter()
const { currentUser } = useSession()

const loading = ref(true)
const errorMessage = ref('')
const rankingEntries = ref([])

const champion = computed(() => rankingEntries.value[0] || null)

function getTone(position) {
  if (position === 1) {
    return 'champion'
  }

  if (position === 2) {
    return 'silver'
  }

  if (position === 3) {
    return 'bronze'
  }

  return 'default'
}

function getInitials(name) {
  return (name || 'Cliente')
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join('')
}

async function loadRanking() {
  loading.value = true
  errorMessage.value = ''

  try {
    await ensureCurrentUser()
    rankingEntries.value = await getRanking()
  } catch (error) {
    errorMessage.value = getErrorMessage(error, 'Nao foi possivel carregar o ranking.')
  } finally {
    loading.value = false
  }
}

function handleLogout() {
  logout()
  router.push({ name: 'home' })
}

onMounted(() => {
  loadRanking()
})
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
          <RouterLink class="nav-link" to="/admin">Painel ADM</RouterLink>
          <RouterLink class="nav-link nav-link-active" to="/ranking">Ranking</RouterLink>
        </nav>

        <div class="profile-actions">
          <div class="profile-points-pill">
            <span>Admin</span>
            <strong>{{ currentUser?.name || 'Rosso' }}</strong>
          </div>
          <button type="button" class="login-nav-button" @click="handleLogout">Sair</button>
        </div>
      </header>

      <section class="profile-hero ranking-hero">
        <p class="profile-kicker">Area administrativa</p>
        <h1>Ranking</h1>
        <p>Top 5 clientes por saldo atual de pontos.</p>
      </section>

      <p v-if="loading" class="home-status-message">Carregando ranking...</p>
      <p v-else-if="errorMessage" class="home-status-message home-status-error">
        {{ errorMessage }}
      </p>

      <section v-else class="profile-card ranking-card">
        <div class="ranking-card-header">
          <div>
            <h2>Top 5 clientes</h2>

          </div>
          <div class="ranking-trophy-art">
            <div class="ranking-trophy-burst" />
            <div class="ranking-trophy-icon">RK</div>
          </div>
        </div>

        <div v-if="!rankingEntries.length" class="home-status-message">
          Nenhum cliente com pontos encontrado.
        </div>

        <div v-else class="ranking-list">
          <article
            v-for="(entry, index) in rankingEntries"
            :key="entry.id"
            :class="['ranking-item', `ranking-item-${getTone(index + 1)}`]"
          >
            <div class="ranking-position">{{ index + 1 }}</div>

            <div class="ranking-avatar-wrap">
              <div class="ranking-avatar-burst" />
              <div class="ranking-avatar">{{ getInitials(entry.name) }}</div>
            </div>

            <div class="ranking-user-copy">
              <h3>{{ entry.name }}</h3>
              <p>ID {{ entry.id }}</p>
            </div>

            <div class="ranking-points">
              <strong>{{ entry.points }}</strong>
              <span>pontos</span>
            </div>

            <div
              v-if="index < 3"
              :class="['ranking-badge', `ranking-badge-${getTone(index + 1)}`]"
            >
              {{ index === 0 ? 'Campeao' : index === 1 ? 'Vice' : '3° lugar' }}
            </div>
          </article>
        </div>
      </section>

      <section class="profile-card ranking-banner">
        <div class="ranking-banner-icon">PT</div>
        <div class="ranking-banner-copy">
          <h2>{{ champion?.name || 'Sem lider atual' }}</h2>
          <p>
            {{ champion ? `${champion.points} pontos no topo do ranking.` : 'Ainda nao ha dados suficientes para destacar um lider.' }}
          </p>
        </div>
      </section>
    </section>
  </main>
</template>
