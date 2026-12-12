<template>
  <SimilarityWorkbench :workspace="workspace" />
</template>
<script setup lang="ts">
import SimilarityWorkbench from '~/components/similarity/SimilarityWorkbench.vue'
import {useSimilarityWorkspace} from '~/composables/useSimilarityWorkspace'
const workspace=useSimilarityWorkspace()
</script>
