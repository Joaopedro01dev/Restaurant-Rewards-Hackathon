<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import {
  getAvailableCoupons,
  getErrorMessage,
  getMyCoupons,
  getRecommendations,
  redeemCoupon,
} from '../services/api'
import { ensureCurrentUser, logout, refreshCurrentUser, useSession } from '../services/session'

const router = useRouter()
const { currentUser } = useSession()

const loading = ref(true)
const pageError = ref('')
const recommendations = ref([])
const availableCoupons = ref([])
const myCoupons = ref([])
const recommendationEmpty = ref('')
const actionMessage = ref('')
const redeemingCouponId = ref(null)

const couponTabs = computed(() => [
  { label: 'Recomendados', count: recommendations.value.length, active: true },
  { label: 'Disponiveis', count: availableCoupons.value.length, active: false },
  { label: 'Ativos', count: myCoupons.value.length, active: false },
])

function formatProbability(value) {
  return `${Math.round(Number(value || 0) * 100)}%`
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

function recommendationStatusText(coupon) {
  if (coupon.status === 'locked_not_enough_points') {
    const missing = Math.max((coupon.points_required || 0) - (currentUser.value?.points || 0), 0)
    return `Need ${missing} more points`
  }

  if (coupon.status === 'already_active') {
    return 'Already redeemed'
  }

  if (coupon.status === 'unavailable_in_catalog') {
    return 'Indisponivel no catalogo'
  }

  return 'Disponivel agora'
}

function canRedeemRecommendation(coupon) {
  return coupon.status === 'available' && coupon.coupon_id
}

async function loadCouponsPage() {
  loading.value = true
  pageError.value = ''
  actionMessage.value = ''
  recommendationEmpty.value = ''

  try {
    await ensureCurrentUser()

    const [recommendationResponse, availableResponse, myCouponsResponse] = await Promise.allSettled([
      getRecommendations(),
      getAvailableCoupons(),
      getMyCoupons(),
    ])

    if (recommendationResponse.status === 'fulfilled') {
      recommendations.value = recommendationResponse.value.ranked_rewards || []
      if (!recommendations.value.length) {
        recommendationEmpty.value = 'No recommendations yet. Place an order first.'
      }
    } else if (recommendationResponse.reason?.status === 404) {
      recommendations.value = []
      recommendationEmpty.value = 'No recommendations yet. Place an order first.'
    } else {
      throw recommendationResponse.reason
    }

    if (availableResponse.status === 'fulfilled') {
      availableCoupons.value = availableResponse.value
    } else {
      throw availableResponse.reason
    }

    if (myCouponsResponse.status === 'fulfilled') {
      myCoupons.value = myCouponsResponse.value
    } else {
      throw myCouponsResponse.reason
    }
  } catch (error) {
    pageError.value = getErrorMessage(error, 'Nao foi possivel carregar seus cupons.')
  } finally {
    loading.value = false
  }
}

async function handleRedeem(couponId) {
  redeemingCouponId.value = couponId
  actionMessage.value = ''

  try {
    await redeemCoupon(couponId)
    await refreshCurrentUser()
    await loadCouponsPage()
    actionMessage.value = 'Cupom resgatado com sucesso.'
  } catch (error) {
    actionMessage.value = getErrorMessage(error, 'Nao foi possivel resgatar o cupom.')
  } finally {
    redeemingCouponId.value = null
  }
}

function handleLogout() {
  logout()
  router.push({ name: 'home' })
}

onMounted(() => {
  loadCouponsPage()
})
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
          <RouterLink class="nav-link" to="/perfil">Perfil</RouterLink>
        </nav>

        <div class="profile-actions">
          <div class="profile-points-pill">
            <span>Seus pontos</span>
            <strong>{{ currentUser?.points ?? 0 }}</strong>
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
        <p>Resgate premios, acompanhe suas recomendacoes e use recompensas ativas.</p>
      </section>

      <p v-if="loading" class="home-status-message">Carregando cupons...</p>
      <p v-else-if="pageError" class="home-status-message home-status-error">
        {{ pageError }}
      </p>
      <p v-else-if="actionMessage" class="home-status-message">
        {{ actionMessage }}
      </p>

      <section class="profile-card coupons-highlight-card">
        <div class="coupons-highlight-copy">
          <div class="coupons-highlight-head">
            <h2>Recomendados para voce</h2>
            <span class="coupons-ia-badge">IA</span>
          </div>

        </div>

        <div class="coupons-highlight-figure">
          <div class="coupons-highlight-burst" />
          <div class="coupons-highlight-avatar">AI</div>
        </div>

        <p v-if="recommendationEmpty" class="home-status-message">{{ recommendationEmpty }}</p>

        <div v-else class="coupons-recommend-grid">
          <article
            v-for="coupon in recommendations"
            :key="`${coupon.reward_type}-${coupon.coupon_id}`"
            class="coupons-recommend-card"
          >
            <div class="coupons-recommend-icon">{{ coupon.reward_type.slice(0, 2).toUpperCase() }}</div>
            <div class="coupons-recommend-copy">
              <h3>{{ coupon.title }}</h3>
              <strong>{{ formatRewardType(coupon.reward_type) }}</strong>
              <p>{{ recommendationStatusText(coupon) }}</p>
            </div>
            <div class="coupons-recommend-side">
              <div class="coupons-points-box">
                <span>{{ coupon.points_required || 0 }}</span>
                <small>{{ formatProbability(coupon.probability) }}</small>
              </div>
              <button
                type="button"
                class="coupons-redeem-button"
                :disabled="!canRedeemRecommendation(coupon) || redeemingCouponId === coupon.coupon_id"
                @click="handleRedeem(coupon.coupon_id)"
              >
                {{ redeemingCouponId === coupon.coupon_id ? 'Resgatando...' : 'Resgatar' }}
              </button>
            </div>
          </article>
        </div>
      </section>

      <section class="profile-card coupons-list-card" id="seus-cupons">
        <div class="coupons-list-header">
          <div>
            <h2>Catalogo e cupons ativos</h2>
            <p>Veja o que voce pode resgatar agora e o que ja esta ativo na sua conta.</p>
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

        <div class="coupons-dual-grid">
          <div>
            <div class="profile-section-header">
              <h3>Disponiveis</h3>
              <span>{{ availableCoupons.length }}</span>
            </div>

            <p v-if="!availableCoupons.length" class="home-status-message">
              Voce nao tem pontos suficientes para novos premios no momento.
            </p>

            <div v-else class="coupons-user-list">
              <article
                v-for="coupon in availableCoupons"
                :key="coupon.id"
                class="coupons-user-item"
              >
                <div class="coupons-user-ticket">
                  <span>{{ coupon.reward_type.slice(0, 2).toUpperCase() }}</span>
                </div>

                <div class="coupons-user-title">
                  <h3>{{ coupon.title }}</h3>
                  <strong>{{ formatRewardType(coupon.reward_type) }}</strong>
                </div>

                <p class="coupons-user-description">
                  {{ coupon.description || 'Recompensa disponivel para resgate imediato.' }}
                </p>

                <div class="coupons-user-meta">
                  <span>Custo:</span>
                  <strong>{{ coupon.points_required }} pontos</strong>
                </div>

                <button
                  type="button"
                  class="profile-outline-button coupons-details-button"
                  :disabled="redeemingCouponId === coupon.id || coupon.already_active"
                  @click="handleRedeem(coupon.id)"
                >
                  {{ coupon.already_active ? 'Ja ativo' : redeemingCouponId === coupon.id ? 'Resgatando...' : 'Resgatar' }}
                </button>
              </article>
            </div>
          </div>

          <div>
            <div class="profile-section-header">
              <h3>Meus cupons</h3>
              <span>{{ myCoupons.length }}</span>
            </div>

            <p v-if="!myCoupons.length" class="home-status-message">
              Nenhum cupom ativo. Resgate um dos premios acima.
            </p>

            <div v-else class="coupons-user-list">
              <article
                v-for="coupon in myCoupons"
                :key="coupon.redemption_id"
                class="coupons-user-item"
              >
                <div class="coupons-user-ticket">
                  <span>AT</span>
                </div>

                <div class="coupons-user-title">
                  <h3>{{ coupon.title }}</h3>
                  <strong>{{ formatRewardType(coupon.reward_type) }}</strong>
                </div>

                <p class="coupons-user-description">
                  {{ coupon.description || 'Cupom pronto para ser aplicado em um pedido.' }}
                </p>

                <div class="coupons-user-meta">
                  <span>Status:</span>
                  <strong>{{ coupon.status }}</strong>
                </div>

                <div class="coupons-user-meta">
                  <span>Resgate:</span>
                  <strong>{{ coupon.points_spent }} pontos</strong>
                </div>
              </article>
            </div>
          </div>
        </div>
      </section>
    </section>
  </main>
</template>
