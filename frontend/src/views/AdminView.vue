<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import {
  createCoupon,
  deleteCoupon,
  getCoupons,
  getErrorMessage,
  getRanking,
  updateCoupon,
} from '../services/api'
import { ensureCurrentUser, logout, useSession } from '../services/session'

const router = useRouter()
const { currentUser } = useSession()

const loading = ref(true)
const errorMessage = ref('')
const successMessage = ref('')
const ranking = ref([])
const coupons = ref([])
const editingCouponId = ref(null)
const formLoading = ref(false)

const rewardTypes = [
  'free_delivery',
  'free_drink',
  'free_dessert',
  'free_side_dish',
  'combo_upgrade',
  'discount_5_percent',
  'discount_10_percent',
  'discount_25_percent',
]

const couponForm = ref({
  code: '',
  title: '',
  description: '',
  value: 0,
  points_required: 0,
  reward_type: rewardTypes[0],
  is_active: true,
})

const stats = computed(() => [
  { icon: 'CP', label: 'Catalogo total', value: coupons.value.length, trend: 'recompensas cadastradas' },
  { icon: 'AT', label: 'Ativos', value: coupons.value.filter((coupon) => coupon.is_active).length, trend: 'cupons em uso no app' },
  { icon: 'RK', label: 'Top clientes', value: ranking.value.length, trend: 'ranking carregado do backend' },
  { icon: 'PT', label: 'Lider atual', value: ranking.value[0]?.points ?? 0, trend: ranking.value[0]?.name || 'sem pedidos ainda' },
])

function resetForm() {
  editingCouponId.value = null
  couponForm.value = {
    code: '',
    title: '',
    description: '',
    value: 0,
    points_required: 0,
    reward_type: rewardTypes[0],
    is_active: true,
  }
}

function editCoupon(coupon) {
  editingCouponId.value = coupon.id
  couponForm.value = {
    code: coupon.code,
    title: coupon.title,
    description: coupon.description || '',
    value: coupon.value,
    points_required: coupon.points_required,
    reward_type: coupon.reward_type,
    is_active: coupon.is_active,
  }
}

async function loadAdminData() {
  loading.value = true
  errorMessage.value = ''

  try {
    await ensureCurrentUser()
    const [rankingResponse, couponResponse] = await Promise.all([getRanking(), getCoupons()])
    ranking.value = rankingResponse
    coupons.value = couponResponse
  } catch (error) {
    errorMessage.value = getErrorMessage(error, 'Nao foi possivel carregar o painel admin.')
  } finally {
    loading.value = false
  }
}

async function submitCoupon() {
  formLoading.value = true
  successMessage.value = ''
  errorMessage.value = ''

  try {
    const payload = {
      ...couponForm.value,
      value: Number(couponForm.value.value),
      points_required: Number(couponForm.value.points_required),
    }

    if (editingCouponId.value) {
      await updateCoupon(editingCouponId.value, payload)
      successMessage.value = 'Cupom atualizado com sucesso.'
    } else {
      await createCoupon(payload)
      successMessage.value = 'Cupom criado com sucesso.'
    }

    resetForm()
    await loadAdminData()
  } catch (error) {
    errorMessage.value = getErrorMessage(error, 'Nao foi possivel salvar o cupom.')
  } finally {
    formLoading.value = false
  }
}

async function disableCoupon(couponId) {
  successMessage.value = ''
  errorMessage.value = ''

  try {
    await deleteCoupon(couponId)
    successMessage.value = 'Cupom desativado com sucesso.'
    await loadAdminData()
  } catch (error) {
    errorMessage.value = getErrorMessage(error, 'Nao foi possivel desativar o cupom.')
  }
}

function handleLogout() {
  logout()
  router.push({ name: 'home' })
}

onMounted(() => {
  loadAdminData()
})
</script>

<template>
  <main class="admin-page">
    <section class="admin-shell">
      <header class="admin-topbar">
        <div class="admin-brand-cluster">
          <RouterLink class="brand-mark admin-brand-link" to="/">
            <div class="brand-sticker">
              <span class="brand-title">ROSSO</span>
              <span class="brand-subtitle">CUCINA ITALIANA</span>
            </div>
          </RouterLink>

          <div class="admin-title-wrap">
            <p class="admin-panel-kicker">Painel</p>
            <h1>Painel ADM</h1>
          </div>
        </div>

        <div class="admin-topbar-actions">
          <RouterLink class="login-nav-button admin-logout-button" to="/ranking">
            Ranking
          </RouterLink>

          <div class="admin-user-pill">
            <div class="admin-user-avatar">AD</div>
            <div class="admin-user-copy">
              <strong>{{ currentUser?.name || currentUser?.email }}</strong>
              <span>Administrador</span>
            </div>
          </div>

          <button type="button" class="login-nav-button admin-logout-button" @click="handleLogout">
            Sair
          </button>
        </div>
      </header>

      <p v-if="loading" class="home-status-message">Carregando painel...</p>
      <p v-else-if="errorMessage" class="home-status-message home-status-error">
        {{ errorMessage }}
      </p>
      <p v-else-if="successMessage" class="home-status-message">
        {{ successMessage }}
      </p>

      <section class="admin-stats-grid" aria-label="Indicadores">
        <article v-for="stat in stats" :key="stat.label" class="admin-stat-card">
          <span class="admin-stat-icon">{{ stat.icon }}</span>
          <div class="admin-stat-copy">
            <span class="admin-stat-label">{{ stat.label }}</span>
            <strong class="admin-stat-value admin-stat-value-red">{{ stat.value }}</strong>
            <small>{{ stat.trend }}</small>
          </div>
        </article>
      </section>

      <section class="admin-main-grid">
        <div class="admin-left-column">
          <div class="admin-section-header">
            <div>
              <p class="admin-section-kicker">Catalogo de recompensas</p>
              <h2>Gerenciar cupons</h2>
            </div>

            <button type="button" class="admin-primary-button" @click="resetForm">
              + Novo cupom
            </button>
          </div>

          <section class="admin-panel-card admin-coupons-card">
            <div class="admin-table-wrap">
              <table class="admin-table">
                <thead>
                  <tr>
                    <th>Codigo</th>
                    <th>Titulo</th>
                    <th>Tipo</th>
                    <th>Pontos</th>
                    <th>Valor</th>
                    <th>Status</th>
                    <th>Acoes</th>
                  </tr>
                </thead>

                <tbody>
                  <tr v-for="coupon in coupons" :key="coupon.id">
                    <td class="admin-table-code">
                      <span class="admin-table-ticket">TK</span>
                      <strong>{{ coupon.code }}</strong>
                    </td>
                    <td>{{ coupon.title }}</td>
                    <td>{{ coupon.reward_type }}</td>
                    <td>{{ coupon.points_required }}</td>
                    <td>{{ coupon.value }}</td>
                    <td>
                      <span :class="['admin-status-badge', coupon.is_active ? 'admin-status-badge-success' : 'admin-status-badge-muted']">
                        {{ coupon.is_active ? 'Ativo' : 'Inativo' }}
                      </span>
                    </td>
                    <td>
                      <div class="admin-table-actions">
                        <button type="button" aria-label="Editar" @click="editCoupon(coupon)">ED</button>
                        <button type="button" aria-label="Desativar" @click="disableCoupon(coupon.id)">DL</button>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </section>

          <section class="admin-panel-card admin-form-card">
            <div class="admin-form-header">
              <div>
                <p class="admin-section-kicker">Formulario</p>
                <h2>{{ editingCouponId ? 'Editar cupom' : 'Criar cupom' }}</h2>
              </div>
              <button type="button" class="admin-close-button" aria-label="Fechar" @click="resetForm">
                X
              </button>
            </div>

            <form class="admin-form-grid" @submit.prevent="submitCoupon">
              <label class="admin-field">
                <span>Codigo</span>
                <input v-model="couponForm.code" type="text" />
              </label>
              <label class="admin-field">
                <span>Titulo</span>
                <input v-model="couponForm.title" type="text" />
              </label>
              <label class="admin-field admin-field-full">
                <span>Descricao</span>
                <input v-model="couponForm.description" type="text" />
              </label>
              <label class="admin-field">
                <span>Valor</span>
                <input v-model="couponForm.value" type="number" min="0" step="0.01" />
              </label>
              <label class="admin-field">
                <span>Pontos necessarios</span>
                <input v-model="couponForm.points_required" type="number" min="0" />
              </label>
              <label class="admin-field">
                <span>Tipo de recompensa</span>
                <select v-model="couponForm.reward_type">
                  <option v-for="rewardType in rewardTypes" :key="rewardType" :value="rewardType">
                    {{ rewardType }}
                  </option>
                </select>
              </label>
              <label class="admin-field">
                <span>Status</span>
                <select v-model="couponForm.is_active">
                  <option :value="true">Ativo</option>
                  <option :value="false">Inativo</option>
                </select>
              </label>

              <div class="admin-form-buttons admin-form-buttons-inline">
                <button type="button" class="admin-secondary-button" @click="resetForm">
                  Cancelar
                </button>
                <button type="submit" class="admin-primary-button" :disabled="formLoading">
                  {{ formLoading ? 'Salvando...' : 'Salvar cupom' }}
                </button>
              </div>
            </form>
          </section>
        </div>

        <aside class="admin-right-column">
          <section class="admin-panel-card admin-top-coupons-card">
            <div class="admin-card-heading">
              <h3>Top 5 clientes</h3>
              <span class="admin-card-accent">*</span>
            </div>

            <ol class="admin-top-list">
              <li v-for="(entry, index) in ranking" :key="entry.id" class="admin-top-item">
                <span class="admin-top-rank">{{ index + 1 }}</span>
                <span class="admin-top-code">{{ entry.name }}</span>
                <div class="admin-top-bar">
                  <span :style="{ width: `${Math.max((entry.points / (ranking[0]?.points || 1)) * 100, 12)}%` }" />
                </div>
                <span class="admin-top-value">{{ entry.points }} pontos</span>
              </li>
            </ol>
          </section>

          <section class="admin-illustration-card">
            <div class="admin-illustration-burst" />
            <div class="admin-illustration-figure">ADM</div>
            <div class="admin-illustration-copy">
              <strong>{{ currentUser?.email }}</strong>
              <span>Gerencie recompensas e acompanhe o ranking em tempo real.</span>
            </div>
          </section>
        </aside>
      </section>
    </section>
  </main>
</template>
