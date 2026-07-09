<script setup>
import { RouterLink } from 'vue-router'
import { useRouter } from 'vue-router'
import { logout, useSession } from '../services/session'

const router = useRouter()
const { isAdmin, isLoggedIn } = useSession()

const categories = [
  { label: 'Todos', icon: '▦', active: true },
  { label: 'Pizzas', icon: '◔' },
  { label: 'Massas', icon: '◫' },
  { label: 'Hamburgueres', icon: '◉' },
  { label: 'Combos', icon: '▣' },
  { label: 'Saladas', icon: '▤' },
  { label: 'Pratos', icon: '◌' },
  { label: 'Sushis & Pokes', icon: '◍' },
  { label: 'Sobremesas', icon: '◐' },
  { label: 'Acompanhamentos', icon: '▧' },
]

const dishes = [
  { name: 'Pizza Quatro Queijos', price: 'R$ 49,90', tone: 'gold' },
  { name: 'Ravioli de Cogumelos', price: 'R$ 46,90', tone: 'cream' },
  { name: 'Sushi Premium Combo', price: 'R$ 79,90', tone: 'red' },
  { name: 'Pizza Familia', price: 'R$ 74,90', tone: 'orange' },
  { name: 'Salada de Atum', price: 'R$ 36,90', tone: 'green' },
  { name: 'Smash Burger', price: 'R$ 34,90', tone: 'brown' },
  { name: 'Salada de Frango Grelhado', price: 'R$ 38,90', tone: 'green' },
  { name: 'Batata Frita', price: 'R$ 16,90', tone: 'gold' },
  { name: 'Salada de Quinoa', price: 'R$ 35,90', tone: 'green' },
  { name: 'Chicken Burger', price: 'R$ 32,90', tone: 'orange' },
  { name: 'Double Bacon Burger', price: 'R$ 41,90', tone: 'brown' },
  { name: 'Combo Burger Grande', price: 'R$ 59,90', tone: 'amber' },
  { name: 'Prato de Frango Grelhado', price: 'R$ 44,90', tone: 'cream' },
  { name: 'Steak com Arroz e Feijao', price: 'R$ 54,90', tone: 'brown' },
  { name: 'Moqueca de Peixe', price: 'R$ 55,90', tone: 'red' },
  { name: 'Poke de Salmao', price: 'R$ 52,90', tone: 'green' },
  { name: 'Carbonara', price: 'R$ 42,90', tone: 'cream' },
  { name: 'Brownie com Sorvete', price: 'R$ 25,90', tone: 'amber' },
  { name: 'Macarrao a Bolonhesa', price: 'R$ 39,90', tone: 'gold' },
  { name: 'Pizza de Pepperoni', price: 'R$ 47,90', tone: 'red' },
]

function handleLogout() {
  logout()
  router.push({ name: 'home' })
}
</script>

<template>
  <main class="menu-page">
    <section class="menu-shell">
      <header class="menu-topbar">
        <div class="brand-mark">
          <div class="brand-sticker">
            <span class="brand-title">ROSSO</span>
            <span class="brand-subtitle">CUCINA ITALIANA</span>
          </div>
          <span class="spark spark-left">✦</span>
        </div>

        <nav class="main-nav" aria-label="Navegacao principal">
          <RouterLink class="nav-link" to="/">Inicio</RouterLink>
          <RouterLink class="nav-link nav-link-active" to="/cardapio">Cardapio</RouterLink>
          <RouterLink class="nav-link" to="/cupons">Cupons</RouterLink>
          <RouterLink class="nav-link" to="/ranking">Ranking</RouterLink>
        </nav>

        <div class="menu-actions">
          <RouterLink v-if="isAdmin" class="login-nav-button menu-login-link" to="/admin">
            Painel ADM
          </RouterLink>
          <RouterLink v-else-if="isLoggedIn" class="login-nav-button menu-login-link" to="/perfil">
            Perfil
          </RouterLink>
          <RouterLink v-else class="login-nav-button menu-login-link" to="/">Login</RouterLink>
          <button v-if="isLoggedIn" class="login-nav-button menu-login-link" type="button" @click="handleLogout">
            Sair
          </button>
        </div>
      </header>

      <section class="menu-hero">
        <div>
          <p class="menu-kicker">Escolha seu favorito</p>
          <h1>Cardapio</h1>
        </div>
        <p class="menu-hero-copy">Escolha seu favorito e aproveite!</p>
      </section>

      <section class="menu-layout">
        <aside class="menu-sidebar" aria-label="Categorias do cardapio">
          <button
            v-for="category in categories"
            :key="category.label"
            :class="['menu-category', { 'menu-category-active': category.active }]"
            type="button"
          >
            <span class="menu-category-icon">{{ category.icon }}</span>
            <span>{{ category.label }}</span>
          </button>
        </aside>

        <div class="menu-grid">
          <article v-for="dish in dishes" :key="dish.name" class="menu-card">
            <button class="menu-favorite" type="button" aria-label="Favoritar prato">♥</button>
            <div :class="['menu-card-image', `menu-card-image-${dish.tone}`]">
              <span>Imagem do prato</span>
            </div>
            <div class="menu-card-body">
              <h2>{{ dish.name }}</h2>
              <div class="menu-card-footer">
                <span class="menu-card-price">{{ dish.price }}</span>
                <button class="menu-card-add" type="button" aria-label="Adicionar item">+</button>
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
            <p>Receba em casa com rapidez e seguranca.</p>
          </div>
        </article>
        <article class="menu-benefit">
          <div class="service-icon">FR</div>
          <div>
            <h3>Ingredientes Frescos</h3>
            <p>Selecionamos os melhores ingredientes todos os dias.</p>
          </div>
        </article>
        <article class="menu-benefit">
          <div class="service-icon">PG</div>
          <div>
            <h3>Pagamento Seguro</h3>
            <p>Seus dados protegidos em todas as compras.</p>
          </div>
        </article>
        <article class="menu-benefit">
          <div class="service-icon">AT</div>
          <div>
            <h3>Atendimento</h3>
            <p>Fale conosco sempre que precisar.</p>
          </div>
        </article>
      </section>
    </section>
  </main>
</template>
