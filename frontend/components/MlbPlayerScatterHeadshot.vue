<template>
  <g class="scatter-headshot" :class="{ selected }" aria-hidden="true" pointer-events="none">
    <defs><clipPath :id="clipId"><circle :cx="x" :cy="y" :r="radius" /></clipPath></defs>
    <circle class="background" :cx="x" :cy="y" :r="radius" />
    <image v-if="photoUrl" :href="photoUrl" :x="x - radius" :y="y - radius" :width="radius * 2" :height="radius * 2"
      :clip-path="`url(#${clipId})`" preserveAspectRatio="xMidYMid slice" @error="sourceIndex++" />
    <text v-else :x="x" :y="y" text-anchor="middle" dominant-baseline="central" :font-size="Math.max(6, radius * .65)">{{ initials }}</text>
    <circle class="outline" :cx="x" :cy="y" :r="radius" />
  </g>
</template>

<script setup lang="ts">
import { useId } from 'vue'
import headshotManifest from '~/data/playerHeadshots.json'
import { playerScatterHeadshotSources } from '~/utils/playerHeadshots'
const props = withDefaults(defineProps<{
  playerId: number
  name: string
  x: number
  y: number
  radius?: number
  selected?: boolean
}>(), { radius: 11, selected: false })
const clipId = `scatter-headshot-${useId()}`.replace(/[^a-zA-Z0-9_-]/g, '-')
const sourceIndex = ref(0)
const sources = computed(() => playerScatterHeadshotSources(props.playerId, headshotManifest))
const photoUrl = computed(() => sources.value[sourceIndex.value] || '')
const initials = computed(() => props.name.trim().split(/\s+/).filter(Boolean).slice(-2).map(p => p[0]).join('').toUpperCase() || '?')
watch(() => props.playerId, () => { sourceIndex.value = 0 })
</script>

<style scoped>
.background { fill: #101820; }
.outline { fill: none; stroke: #a5d7ed; stroke-width: 1; }
.selected .outline { stroke: var(--color-primary); stroke-width: 2; }
text { fill: #e8f2ff; font-weight: 700; }
</style>
