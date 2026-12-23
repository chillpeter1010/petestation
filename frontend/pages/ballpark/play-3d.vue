<template>
  <main v-if="failure" class="plaza-entry" role="alert">
    <h1>3D 廣場</h1>
    <p>{{ failure }}</p>
    <div>
      <button type="button" @click="retry">重新載入</button>
      <a :href="mapHref">回到 2D 地圖</a>
    </div>
  </main>
  <component :is="experience" v-else-if="experience" />
  <main v-else class="plaza-entry" role="status">
    <p>正在載入 3D 廣場…</p>
    <a :href="mapHref">回到 2D 地圖</a>
  </main>
</template>

<script setup lang="ts">
import type { Component } from 'vue'

useHead({
  title: '3D 廣場 · DaPeter Ballpark',
  meta: [{ name: 'description', content: '從廣場、入口與練習區查看 Clubhouse 的空間與光影。' }]
})

// Keep the route and its recovery links independent of the 3D module graph.
const experience = shallowRef<Component>()
const failure = ref('')
const route = useRoute()
const router = useRouter()
const mapHref = computed(() => {
  const { team, room, year } = route.query
  return router.resolve({ path: '/ballpark', query: { view: 'map', team, room, year } }).href
})
function report(stage: string, error: unknown) {
  console.error('[Ballpark]', stage, error)
  failure.value = error instanceof Error ? stage + ' · ' + error.message : stage
}
function retry() {
  // A failed ES module can stay rejected for the lifetime of this document.
  window.location.reload()
}
onErrorCaptured((error, instance, info) => {
  if (info.includes('event handler') || info.includes('unmounted')) return
  const name = instance?.$options.name || '廣場'
  report(name + ' 載入失敗（' + info + '）', error)
  return false
})
onMounted(async () => {
  try {
    experience.value = (await import('~/components/ballpark/PlazaExperience.client.vue')).default
  } catch (error) {
    report('廣場主程式載入失敗', error)
  }
})
</script>

<style scoped>
.plaza-entry { padding: clamp(24px, 8vw, 96px) 24px; color: #fff; text-align: center; overflow-wrap: anywhere; }
.plaza-entry h1 { color: #f3a22c; font-size: 22px; }
.plaza-entry div { display: flex; justify-content: center; gap: 20px; align-items: center; }
.plaza-entry a { color: #ffcb78; }
.plaza-entry button { background: #f3a22c; color: #16120c; border: 0; border-radius: 7px; padding: 10px 16px; cursor: pointer; }
</style>
