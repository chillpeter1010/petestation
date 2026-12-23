<template>
  <section class="park-sheet park-board" aria-label="賽程記分板">
    <header><strong>MLB　／　賽程與比分</strong><button type="button" @click="emit('close')">收起 ↑</button></header>
    <div class="board-options">
      <select :value="year" aria-label="球季" @change="emit('scope',Number(value($event)),team,'')">
        <option v-for="y in [2026,2025,2024,2023,2022,2021]" :key="y">{{ y }}</option>
      </select>
      <button type="button" aria-label="前一天" :disabled="!date || date.endsWith('01-01')" @click="day(-1)">‹</button>
      <input type="date" :value="date" :min="year+'-01-01'" :max="year+'-12-31'" aria-label="比賽日期" @change="emit('scope',year,team,value($event))">
      <button type="button" aria-label="後一天" :disabled="!date || date.endsWith('12-31')" @click="day(1)">›</button>
      <select :value="team" aria-label="瀏覽球隊" @change="emit('scope',year,value($event),date)">
        <option value="">全部球隊</option>
        <option v-for="item in MLB_TEAMS" :key="item.id" :value="item.code">{{ item.code }} · {{ item.name }}</option>
      </select>
      <label><input v-model="scores" type="checkbox"> 顯示最終比分</label>
    </div>
    <div class="park-games">
      <button v-for="g in games" :key="g.game_pk" type="button" :aria-pressed="selected===g.game_pk" @click="emit('game',g.game_pk)">
        <small>{{ selected===g.game_pk?'觀賽中':'#'+g.game_pk }}</small>
        <span v-for="side in sides" :key="side">
          <slot name="logo" :team="g[side]" />{{ g[side] }}
          <span v-if="side==='home_team'" class="home-badge" title="主隊" aria-label="主隊">H</span>
          <b v-if="scores">{{ (side==='away_team'?g.away_score:g.home_score)??'—' }}</b>
        </span>
      </button>
    </div>
    <p v-if="boardError" role="alert">{{ boardError }} <button type="button" @click="emit('scope',year,team,date)">重試</button></p>
    <p v-else-if="!games.length">{{ loading?'讀取賽程中…':'當日沒有可選場次，請切換日期或球隊。' }}</p>
  </section>
</template>
<script setup lang="ts">
import { MLB_TEAMS } from '~/config/mlbTeams'
import type { StadiumGame } from '../charts/replay3d/stadium'
const props=defineProps<{games:StadiumGame[];selected?:number;year:number;team:string;date:string;loading:boolean;boardError?:string}>()
const emit=defineEmits<{scope:[year:number,team:string,date:string];game:[id:number];close:[]}>()
const scores=ref(true)
const sides=['away_team','home_team'] as const
const value=(e:Event)=>(e.target as HTMLInputElement).value
function day(delta:number){
  const d=new Date(props.date.slice(0,10)+'T00:00:00Z')
  d.setUTCDate(d.getUTCDate()+delta)
  emit('scope',props.year,props.team,d.toISOString().slice(0,10))
}
</script>
