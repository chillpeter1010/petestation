<template>
  <header class="global-site-navigation" :class="{ 'has-account': hasAccount }">
    <PetehubLogo size="compact" :aria-label="`${brandName} home`" />
    <nav aria-label="全站頁面導覽">
      <NuxtLink v-for="item in beforeTeams" :key="item.to" :to="item.to" :class="{ active: active(item.to) }" :aria-current="active(item.to) ? 'page' : undefined">{{ item.label }}</NuxtLink>
      <HomeTeamMenu :hover-open="false" />
      <NuxtLink v-for="item in sections" :key="item.to" :to="item.to" :class="{ active: active(item.to) }" :aria-current="active(item.to) ? 'page' : undefined">{{ item.label }}</NuxtLink>
    </nav>
  </header>
</template>

<script setup lang="ts">
defineProps<{ hasAccount: boolean }>()
const route = useRoute()
const { brandName } = useSiteBrand()
const beforeTeams = [{ label: 'Ballpark', to: '/ballpark' }]
const sections = [
  { label: 'Pitchers', to: '/pitchers' }, { label: 'Batters', to: '/batters' },
  { label: 'Fielders', to: '/fielders' }, { label: 'Games', to: '/games/today' }, { label: 'Lab', to: '/lab' }
]
function active(path: string) {
  if (path === '/pitchers') return /^\/(pitchers|pitcher-personal|comparison|rotation|leaderboards)(\/|$)/.test(route.path)
  if (path === '/batters') return /^\/(batters|batter-personal)(\/|$)/.test(route.path)
  if (path === '/games/today') return route.path.startsWith('/games')
  return route.path === path || route.path.startsWith(`${path}/`)
}
</script>

<style scoped>
.global-site-navigation { --home-orange: var(--brand-orange); position: sticky; top: 0; z-index: 65; display: grid; grid-template-columns: 150px minmax(0, 1fr); align-items: center; gap: 16px; min-height: 76px; padding: 8px 20px; border-bottom: 1px solid var(--color-border); background: var(--color-background); }
.global-site-navigation.has-account { padding-right: 190px; }
.global-site-navigation > :deep(.petehub-logo) { width: 140px; }
nav { display: flex; align-items: center; justify-content: flex-end; flex-wrap: wrap; gap: 8px; min-width: 0; }
nav > a, nav :deep(.home-team-menu > button) { display: inline-flex; align-items: center; justify-content: center; min-height: 40px; height: auto; border: 1px solid var(--color-border); border-radius: 999px; padding: 8px 18px; color: var(--color-text); background: var(--color-background); font-family: inherit; font-size: 14px; font-weight: 850; line-height: 1.2; text-decoration: none; white-space: nowrap; }
nav :deep(.home-team-menu) { position: static; }
nav :deep(.home-team-menu__panel) { top: 100%; left: 12px; right: 12px; width: min(720px, calc(100vw - 24px)); max-height: min(65vh, 520px); margin-inline: auto; overflow-y: auto; }
nav > a:hover, nav > a.active, nav :deep(.home-team-menu > button:hover), nav :deep(.home-team-menu > button[aria-expanded="true"]) { border-color: var(--brand-orange); color: #111; background: var(--brand-orange); }
nav > a:focus-visible, nav :deep(button:focus-visible) { outline: 2px solid var(--brand-orange); outline-offset: 3px; }
@media(max-width: 1100px) { .global-site-navigation, .global-site-navigation.has-account { grid-template-columns: 1fr; padding: 8px 14px 12px; gap: 6px; } nav { justify-content: center; } .global-site-navigation > :deep(.petehub-logo) { width: 105px; } nav > a, nav :deep(.home-team-menu > button) { min-height: 36px; padding: 7px 12px; font-size: 13px; } }
</style>
