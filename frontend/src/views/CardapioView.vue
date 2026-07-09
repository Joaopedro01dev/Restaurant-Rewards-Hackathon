<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { createOrder, getDishes, getErrorMessage, getMyCoupons } from '../services/api'
import { withDishImage } from '../services/dishImages'
import { ensureCurrentUser, isAdminUser, logout, refreshCurrentUser, useSession } from '../services/session'

const router = useRouter()
const { currentUser, isAdmin, isLoggedIn } = useSession()

const dishes = ref([])
const dishesLoading = ref(true)
const dishesError = ref('')
const dishesMessage = ref('')
const selectedCategory = ref('Todos')
const activeCoupons = ref([])
const modalOpen = ref(false)
const selectedDish = ref(null)
const orderLoading = ref(false)
const orderError = ref('')
const orderSuccess = ref('')
const orderForm = ref({
  quantity: 1,
  payment_method: 'pix',
  period: 'dinner',
  delivery: 7.9,
  reward_redemption_id: '',
})

const paymentOptions = [
  { value: 'pix', label: 'Pix' },
  { value: 'cash', label: 'Dinheiro' },
  { value: 'credit_card', label: 'Cartao de credito' },
  { value: 'debit_card', label: 'Cartao de debito' },
]

const periodOptions = [
  { value: 'morning', label: 'Manha' },
  { value: 'lunch', label: 'Almoco' },
  { value: 'afternoon', label: 'Tarde' },
  { value: 'dinner', label: 'Jantar' },
  { value: 'late_night', label: 'Noite' },
]

const categories = computed(() => {
  const names = [...new Set(dishes.value.map((dish) => dish.category_name || 'Sem categoria'))]
  return ['Todos', ...names]
})

const filteredDishes = computed(() => {
  if (selectedCategory.value === 'Todos') {
    return dishes.value
  }

  return dishes.value.filter((dish) => (dish.category_name || 'Sem categoria') === selectedCategory.value)
})

function formatCurrency(value) {
  return new Intl.NumberFormat('pt-BR', {
    style: 'currency',
    currency: 'BRL',
  }).format(Number(value || 0))
}

function formatDate(date) {
  return date ? new Date(date).toLocaleDateString('pt-BR') : '-'
}

function formatTone(category) {
  const toneMap = {
    pizza: 'red',
    massas: 'cream',
    massa: 'cream',
    sobremesa: 'amber',
    salada: 'green',
    combo: 'gold',
    bebida: 'orange',
  }

  const match = Object.entries(toneMap).find(([key]) => (category || '').toLowerCase().includes(key))
  return match?.[1] || 'brown'
}
async function loadDishes() {
  if (!isLoggedIn.value) {
    dishes.value = []
    dishesError.value = ''
    dishesMessage.value = 'Faca login para carregar o cardapio dinamico e fazer pedidos.'
    dishesLoading.value = false
    return
  }

  dishesLoading.value = true
  dishesError.value = ''
  dishesMessage.value = ''

  try {
    const response = await getDishes()
    dishes.value = response.map(withDishImage)
  } catch (error) {
    if (error?.status !== 401) {
      dishesError.value = getErrorMessage(error, 'Nao foi possivel carregar o cardapio.')
    }
  } finally {
    dishesLoading.value = false
  }
}

async function loadActiveCoupons() {
  if (!isLoggedIn.value || isAdmin.value) {
    activeCoupons.value = []
    return
  }

  try {
    activeCoupons.value = await getMyCoupons()
  } catch (error) {
    console.error(error)
    activeCoupons.value = []
  }
}

function resetOrderForm() {
  orderForm.value = {
    quantity: 1,
    payment_method: 'pix',
    period: 'dinner',
    delivery: 7.9,
    reward_redemption_id: '',
  }
  orderError.value = ''
  orderSuccess.value = ''
}

async function openOrderModal(dish) {
  if (!isLoggedIn.value) {
    router.push({ name: 'home', query: { auth: 'login' } })
    return
  }

  try {
    const user = await ensureCurrentUser()
    if (isAdminUser(user)) {
      orderError.value = 'Somente clientes podem fazer pedidos.'
      return
    }
  } catch (error) {
    orderError.value = getErrorMessage(error, 'Nao foi possivel validar sua sessao.')
    return
  }

  selectedDish.value = dish
  resetOrderForm()
  await loadActiveCoupons()
  modalOpen.value = true
}

function closeOrderModal() {
  modalOpen.value = false
  selectedDish.value = null
  resetOrderForm()
}

async function submitOrder() {
  if (!selectedDish.value) {
    return
  }

  orderLoading.value = true
  orderError.value = ''
  orderSuccess.value = ''

  try {
    const response = await createOrder({
      dishe_id: selectedDish.value.id,
      quantity: Number(orderForm.value.quantity),
      payment_method: orderForm.value.payment_method,
      period: orderForm.value.period,
      delivery: Number(orderForm.value.delivery),
      reward_redemption_id: orderForm.value.reward_redemption_id
        ? Number(orderForm.value.reward_redemption_id)
        : null,
    })

    orderSuccess.value = `Pedido criado com sucesso. +${response.points_earned} pontos.`
    await refreshCurrentUser()
    await loadActiveCoupons()
  } catch (error) {
    orderError.value = getErrorMessage(error, 'Nao foi possivel criar o pedido.')
  } finally {
    orderLoading.value = false
  }
}

function handleLogout() {
  logout()
  router.push({ name: 'home' })
}

function handleLogin() {
  router.push({ name: 'home', query: { auth: 'login' } })
}

function handleReserveClick() {
  if (!isLoggedIn.value) {
    handleLogin()
    return
  }

  router.push({ name: 'cupons' })
}

onMounted(async () => {
  try {
    await ensureCurrentUser()
  } catch (error) {
    console.error(error)
  }

  await loadDishes()
  await loadActiveCoupons()
})
</script>

<template>
  <main class="menu-page">
    <section class="menu-shell">
      <header class="topbar">
        <div class="brand-mark">
          <div class="brand-sticker">
            <span class="brand-title">ROSSO</span>
            <span class="brand-subtitle">CUCINA ITALIANA</span>
          </div>
          <span class="spark spark-left">*</span>
        </div>

        <nav class="main-nav" aria-label="Navegacao principal">
          <RouterLink class="nav-link" to="/">Inicio</RouterLink>
          <RouterLink class="nav-link nav-link-active" to="/cardapio">Cardapio</RouterLink>
          <RouterLink v-if="!isAdmin" class="nav-link" to="/cupons">Cupons</RouterLink>
          <RouterLink v-if="isAdmin" class="nav-link" to="/ranking">Ranking</RouterLink>
        </nav>

        <div class="topbar-actions">
          <div v-if="isLoggedIn && currentUser" class="topbar-user-card">
            <span>{{ currentUser.email }}</span>
            <small>
              {{ isAdmin ? `Desde ${formatDate(currentUser.created_at)}` : `${currentUser.points} pontos` }}
            </small>
          </div>
          <RouterLink v-if="isAdmin" class="login-nav-button admin-nav-link" to="/admin">
            Painel ADM
          </RouterLink>
          <RouterLink v-else-if="isLoggedIn" class="login-nav-button admin-nav-link" to="/perfil">
            Perfil
          </RouterLink>
          <button v-if="!isLoggedIn" class="login-nav-button" type="button" @click="handleLogin">
            Login
          </button>
          <button v-if="isLoggedIn" class="login-nav-button menu-login-link" type="button" @click="handleLogout">
            Sair
          </button>
          <button class="reserve-button" type="button" @click="handleReserveClick">
            Pedir agora
          </button>
        </div>
      </header>

      <section class="menu-hero">
        <div>
          <p class="menu-kicker">Escolha seu favorito</p>
          <h1>Cardapio</h1>
        </div>
      </section>

      <p v-if="dishesLoading" class="home-status-message">Carregando pratos...</p>
      <p v-else-if="dishesMessage" class="home-status-message">
        {{ dishesMessage }}
      </p>
      <p v-else-if="dishesError" class="home-status-message home-status-error">
        {{ dishesError }}
      </p>
      <p v-else-if="orderError && !modalOpen" class="home-status-message home-status-error">
        {{ orderError }}
      </p>

      <section v-else class="menu-layout">
        <aside class="menu-sidebar" aria-label="Categorias do cardapio">
          <button
            v-for="category in categories"
            :key="category"
            :class="['menu-category', { 'menu-category-active': selectedCategory === category }]"
            type="button"
            @click="selectedCategory = category"
          >
            <span class="menu-category-icon">{{ category.slice(0, 2).toUpperCase() }}</span>
            <span>{{ category }}</span>
          </button>
        </aside>

        <div class="menu-grid">
          <article v-for="dish in filteredDishes" :key="dish.id" class="menu-card">
            <div :class="['menu-card-image', `menu-card-image-${formatTone(dish.category_name)}`]">
              <img
                v-if="dish.imageSrc"
                :src="dish.imageSrc"
                :alt="dish.imageAlt"
                class="menu-card-photo"
              />
              <span class="menu-card-image-label">{{ dish.category_name || 'Prato do dia' }}</span>
            </div>
            <div class="menu-card-body">
              <h2>{{ dish.name }}</h2>
              <p class="menu-card-category">{{ dish.category_name || 'Sem categoria' }}</p>
              <div class="menu-card-footer">
                <span class="menu-card-price">{{ formatCurrency(dish.price) }}</span>
                <button
                  class="menu-card-add"
                  type="button"
                  :disabled="isAdmin"
                  @click="openOrderModal(dish)"
                >
                  {{ isAdmin ? 'ADM' : '+' }}
                </button>
              </div>
            </div>
          </article>
        </div>
      </section>

      <section class="menu-benefits" id="sobre">
        <article class="menu-benefit">
          <div class="service-icon">DL</div>
          <div>
            <h3>Entrega Rapida</h3>
            <p>Defina a taxa de entrega e deixe o backend calcular total e pontos.</p>
          </div>
        </article>
        <article class="menu-benefit">
          <div class="service-icon">CP</div>
          <div>
            <h3>Use seus cupons</h3>
            <p>Cupons ativos aparecem no modal de pedido para serem consumidos.</p>
          </div>
        </article>
        <article class="menu-benefit">
          <div class="service-icon">PT</div>
          <div>
            <h3>Pontos automaticos</h3>
            <p>A pontuacao vem do backend, sem calculo fixo no frontend.</p>
          </div>
        </article>
      </section>
    </section>

    <div v-if="modalOpen" class="order-overlay" @click="closeOrderModal">
      <section class="order-modal" @click.stop>
        <div class="order-modal-header">
          <div>
            <p class="section-kicker">Novo pedido</p>
            <h2>{{ selectedDish?.name }}</h2>
          </div>
          <button type="button" class="navbar-login-close" @click="closeOrderModal">Fechar</button>
        </div>

        <form class="order-form" @submit.prevent="submitOrder">
          <label class="admin-field">
            <span>Quantidade</span>
            <input v-model="orderForm.quantity" type="number" min="1" />
          </label>

          <label class="admin-field">
            <span>Pagamento</span>
            <select v-model="orderForm.payment_method">
              <option v-for="option in paymentOptions" :key="option.value" :value="option.value">
                {{ option.label }}
              </option>
            </select>
          </label>

          <label class="admin-field">
            <span>Periodo</span>
            <select v-model="orderForm.period">
              <option v-for="option in periodOptions" :key="option.value" :value="option.value">
                {{ option.label }}
              </option>
            </select>
          </label>

          <label class="admin-field">
            <span>Taxa de entrega</span>
            <input v-model="orderForm.delivery" type="number" min="0" step="0.01" />
          </label>

          <label class="admin-field order-form-full">
            <span>Cupom ativo</span>
            <select v-model="orderForm.reward_redemption_id">
              <option value="">Nenhum</option>
              <option
                v-for="coupon in activeCoupons"
                :key="coupon.redemption_id"
                :value="coupon.redemption_id"
              >
                {{ coupon.title }} - {{ coupon.reward_type }}
              </option>
            </select>
          </label>

          <p class="home-status-message">
            Preco base: {{ formatCurrency(selectedDish?.price) }}
          </p>
          <p v-if="orderError" class="home-status-message home-status-error">
            {{ orderError }}
          </p>
          <p v-if="orderSuccess" class="home-status-message">
            {{ orderSuccess }}
          </p>

          <div class="order-modal-actions">
            <button type="button" class="admin-secondary-button" @click="closeOrderModal">
              Fechar
            </button>
            <button type="submit" class="admin-primary-button" :disabled="orderLoading">
              {{ orderLoading ? 'Enviando...' : 'Confirmar pedido' }}
            </button>
          </div>
        </form>
      </section>
    </div>
  </main>
</template>
