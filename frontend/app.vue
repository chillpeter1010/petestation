<template>
  <NuxtLayout>
    <GlobalSiteNavigation v-if="!isAuthPage && route.path !== '/'" :has-account="Boolean(auth.user.value) && !isBallparkPage" />
    <AuthUserMenu v-if="auth.user.value && !isAuthPage && !isBallparkPage" />
    <BallparkClassicReturn v-if="!isAuthPage && !isBallparkPage" />
    <div
      class="app-page-shell"
      :class="{
        'app-page-shell--ballpark': isBallparkPage
      }"
    >
      <NuxtPage />
    </div>
  </NuxtLayout>
</template>

<script setup lang="ts">
import GlobalSiteNavigation from '~/components/GlobalSiteNavigation.vue'

type ThemeMode = 'light' | 'dark'

const theme = useState<ThemeMode>('theme-mode', () => 'dark')
const route = useRoute()
const auth = useAuth()
// Capture explicit Ballpark origin before individual Classic pages normalize their own query.
useBallparkReturn()
const isAuthPage = computed(() => route.path === '/login' || route.path === '/register')
const isBallparkPage = computed(() => route.path.replace(/\/+$/, '') === '/ballpark' || route.path.startsWith('/ballpark/play'))

useHead(() => ({
  bodyAttrs: { 'data-ballpark': isBallparkPage.value ? 'true' : undefined },
  htmlAttrs: {
    'data-theme': theme.value
  }
}))

function applyTheme(value: ThemeMode) {
  document.documentElement.dataset.theme = value
  localStorage.setItem('theme-mode', value)
}

watch(theme, (value) => {
  if (import.meta.client) {
    applyTheme(value)
  }
})

onMounted(() => {
  const savedTheme = localStorage.getItem('theme-mode')
  if (savedTheme === 'dark' || savedTheme === 'light') {
    theme.value = savedTheme
    applyTheme(savedTheme)
    return
  }
  applyTheme(theme.value)
})
</script>
