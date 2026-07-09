<script setup>
import { onBeforeUnmount, onMounted } from 'vue'
import { RouterView, useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()

function handleAuthExpired() {
  if (route.name === 'home' && route.query.auth === 'login' && route.query.expired === '1') {
    return
  }

  router.replace({
    name: 'home',
    query: {
      auth: 'login',
      expired: '1',
    },
  })
}

onMounted(() => {
  window.addEventListener('auth-expired', handleAuthExpired)
})

onBeforeUnmount(() => {
  window.removeEventListener('auth-expired', handleAuthExpired)
})
</script>

<template>
  <RouterView />
</template>
