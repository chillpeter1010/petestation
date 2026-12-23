<template>
  <div :class="park?'stadium-analysis park-sheet':'classic-analysis'">
    <nav aria-label="Game analysis"><button v-if="park" type="button" @click="setMode('replay')">收起 ×</button><button v-for="item in navigationModes" :key="item" type="button" :aria-pressed="mode===item" @click="setMode(item)">{{ item === 'replay' ? 'In game' : item }}</button></nav>
    <label v-if="mode!=='box' && !park">Pitcher<select :value="pitcherId || ''" @change="setPitcher(Number(($event.target as HTMLSelectElement).value))"><option value="">Select pitcher</option><option v-for="player in pitchers" :key="player.pitcher_id" :value="player.pitcher_id">{{ player.name }} · {{ player.team }}</option></select></label>
    <template v-if="mode==='box'">
      <LazyDataTable v-for="team in detail.batting || []" :key="`bat-${team.team}`" :title="`${team.team} batting`" :table="boxTable(team.hitters,['name','position','pa','ab','hits','home_runs','walks','strikeouts','average'])" />
      <LazyDataTable v-for="team in detail.teams" :key="team.team" :title="`${team.team} pitching`" :table="boxTable(team.pitchers,['name','ip','hits','runs','earned_runs','walks','strikeouts','pitches','era'])" />
    </template>
    <PitchReplayPanel v-else-if="mode==='replay' && selectedPitcher && gameId" :key="`${year}:${gameId}:${pitcherId}`"
      title="In game" :year="year" :game-pk="gameId" :pitcher-id="selectedPitcher.pitcher_id" :pitcher-name="selectedPitcher.name" />
    <LazyGamePitcherAnalysisPanel v-else-if="selectedPitcher && gameId" :key="`${year}:${gameId}:${pitcherId}:${mode}`" :year="year" :game-pk="gameId" :pitcher-id="selectedPitcher.pitcher_id" :pitcher-name="selectedPitcher.name" :mode="mode" @select-pitch="emit('pitch',$event)" />
    <p v-else>No pitcher analysis is available for this selection.</p>
  </div>
</template>
<script setup lang="ts">
import type { TablePayload } from '~/types/api'
import type { StadiumDetail, StadiumPitcher } from '../charts/replay3d/stadium'
import type { Mode } from './useBallparkGame'
const props=defineProps<{park?:boolean;mode:Mode;detail:StadiumDetail;year:number;gameId?:number;pitcherId?:number;pitchers:StadiumPitcher[];selectedPitcher?:StadiumPitcher}>()
const emit=defineEmits<{mode:[value:Mode];pitcher:[value:number];pitch:[row:Record<string,unknown>]}>()
const setMode=(value:Mode)=>emit('mode',value)
const setPitcher=(value:number)=>emit('pitcher',value)
const modes:Mode[]=['box','location','sequence','movement','replay']
const navigationModes=props.park?modes.filter(item=>item!=='replay'):modes
const PitchReplayPanel = defineAsyncComponent(() => import('~/components/charts/PitchReplayPanel.vue'))
function boxTable(rows:Record<string,unknown>[],columns:string[]):TablePayload{return {columns:columns.map(key=>({key,label:key.replaceAll('_',' ')})),rows}}
</script>
<style scoped>
.classic-analysis{display:contents}
nav{display:flex;flex-wrap:wrap;gap:12px;align-items:end}label{display:grid;gap:6px;min-width:0}select,input,button{min-height:42px;padding:8px;border:1px solid #5b6a72;border-radius:6px;color:var(--color-foreground);background:var(--color-surface);font:inherit;max-width:100%}button{cursor:pointer}button[aria-pressed=true]{border-color:#ffb441;color:#ffb441}
</style>
