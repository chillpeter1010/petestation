<template>
  <NuxtLink :to="destination" no-prefetch><slot /></NuxtLink>
</template>

<script setup lang="ts">
import type { RouteLocationRaw } from 'vue-router'

// Include the source in the href as well as the session token, including for new tabs.
const props=defineProps<{to:RouteLocationRaw}>()
const router=useRouter()
const origin=inject<ComputedRef<string>|null>('ballpark-walk-url',null)
const destination=computed(()=>{
  if(!origin?.value) return props.to
  const {path,query,hash}=router.resolve(props.to)
  return {path,hash,query:{...query,ballpark_from:origin.value}}
})
</script>
