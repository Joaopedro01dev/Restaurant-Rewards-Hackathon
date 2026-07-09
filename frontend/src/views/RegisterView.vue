<script setup>
import { ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { getErrorMessage } from '../services/api'
import { registerAccount, useSession } from '../services/session'

const router = useRouter()
const { isLoggedIn } = useSession()

const name = ref('')
const email = ref('')
const password = ref('')
const loading = ref(false)
const errorMessage = ref('')
const successMessage = ref('')

async function submitRegister() {
  errorMessage.value = ''
  successMessage.value = ''

  if (name.value.trim() === '' || email.value.trim() === '' || password.value === '') {
    errorMessage.value = 'Preencha nome, email e senha.'
    return
  }

  loading.value = true

  try {
    const response = await registerAccount({
      name: name.value.trim(),
      email: email.value.trim(),
      password: password.value,
    })

    successMessage.value = response.access_token
      ? 'Conta criada com sucesso. Redirecionando...'
      : 'Conta criada com sucesso. Faca login para continuar.'

    window.setTimeout(() => {
      router.push({ name: response.access_token ? 'home' : 'home', query: response.access_token ? {} : { auth: 'login' } })
    }, 500)
  } catch (error) {
    errorMessage.value = getErrorMessage(error, 'Nao foi possivel criar a conta.')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="auth-page">
    <section class="auth-shell">
      <header class="topbar auth-topbar">
        <div class="brand-mark">
          <div class="brand-sticker">
            <span class="brand-title">ROSSO</span>
            <span class="brand-subtitle">CUCINA ITALIANA</span>
          </div>
        </div>

        <div class="topbar-actions">
          <RouterLink class="login-nav-button" to="/">Voltar</RouterLink>
        </div>
      </header>

      <section class="auth-card">
        <div class="auth-copy">
          <p class="section-kicker">Criar conta</p>
          <h1>Entre no programa de fidelidade</h1>
          <p>
            Cadastre-se para acumular pontos, ver recomendacoes da IA e resgatar cupons.
          </p>
        </div>

        <form class="auth-form" @submit.prevent="submitRegister">
          <label class="admin-field">
            <span>Nome</span>
            <input v-model="name" type="text" placeholder="Ana" />
          </label>

          <label class="admin-field">
            <span>Email</span>
            <input v-model="email" type="email" placeholder="ana@email.com" />
          </label>

          <label class="admin-field">
            <span>Senha</span>
            <input v-model="password" type="password" placeholder="Minimo 6 caracteres" />
          </label>

          <button class="admin-primary-button auth-submit" type="submit" :disabled="loading">
            {{ loading ? 'Criando conta...' : 'Cadastrar' }}
          </button>

          <p v-if="errorMessage" class="home-status-message home-status-error">
            {{ errorMessage }}
          </p>
          <p v-if="successMessage" class="home-status-message">
            {{ successMessage }}
          </p>

          <p class="navbar-login-register">
            {{ isLoggedIn ? 'Voce ja esta autenticado.' : 'Ja tem conta?' }}
            <RouterLink class="navbar-login-register-link" :to="isLoggedIn ? '/' : '/?auth=login'">
              {{ isLoggedIn ? 'Ir para a home' : 'Fazer login' }}
            </RouterLink>
          </p>
        </form>
      </section>
    </section>
  </main>
</template>
