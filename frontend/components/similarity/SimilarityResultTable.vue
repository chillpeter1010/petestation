<template>
 <DataTable density="research" :table="table" :max-rows="maxRows" link-column="name" headshot-column="name" :headshot-size="44" :link-to="playerLink" expandable row-key="player_id" :empty-text="emptyText" @row-toggle="choose">
  <template #expanded="{row}"><slot name="expanded" :row="row"><button type="button" class="compare-button" @click="emit('select',Number(row.player_id))">比較此球員</button></slot></template>
 </DataTable>
</template>
<script setup lang="ts">
import type {TablePayload} from '~/types/api'
withDefaults(defineProps<{table:TablePayload;maxRows:number;playerLink:(row:Record<string,unknown>)=>string|Record<string,unknown>|undefined;emptyText?:string}>(),{emptyText:'沒有符合展示條件的球員。'})
const emit=defineEmits<{select:[id:number]}>()
function choose(row:Record<string,unknown>,expanded:boolean){if(expanded)emit('select',Number(row.player_id))}
</script>
<style scoped>
.compare-button{border:1px solid #52617b;border-radius:8px;color:#deebfa;background:transparent;padding:8px 13px;font:inherit;cursor:pointer}.compare-button:focus-visible{outline:2px solid #efa633;outline-offset:3px}
</style>
