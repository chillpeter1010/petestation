<template>
  <section class="game-bridge">
    <div class="toolbar">
      <label>Date<input v-model="date" type="date"></label><button type="button" @click="loadGames">Load games</button>
      <label>Game<select :value="gameId || ''" @change="chooseGame(Number(($event.target as HTMLSelectElement).value))"><option value="">Select game</option><option v-for="game in games" :key="game.game_pk" :value="game.game_pk">{{ game.game_date }} · {{ game.away_team }} {{ game.away_score ?? '—' }} @ {{ game.home_team }} {{ game.home_score ?? '—' }}</option></select></label>
      <BallparkToolLink :to="gameLink" @click="emit('classic')">Game · {{ mode==='replay'?'In game':mode }} ↗</BallparkToolLink>
    </div>
    <p v-if="notice" role="status">{{ notice }}</p>
    <p v-if="loading" role="status">Loading game data…</p><p v-if="error" role="alert">{{ error }} <button type="button" @click="loadGames">Retry</button></p>
    <p v-if="!loading && !error && !games.length">No games in this snapshot for the selected date/team.</p>
    <template v-if="detail && !loading && !error">
      <BallparkAnalysis :mode="mode" :detail="detail" :year="year" :game-id="gameId" :pitcher-id="pitcherId"
        :pitchers="pitchers" :selected-pitcher="selectedPitcher" @mode="setMode" @pitcher="setPitcher" @pitch="emit('pitch',$event)" />
    </template>
  </section>
</template>
<script setup lang="ts">
import { useBallparkGame } from './useBallparkGame'
import BallparkAnalysis from './BallparkAnalysis.vue'
const props=defineProps<{year:number;team:string;initialMode?:string}>()
const emit=defineEmits<{classic:[];pitch:[row:Record<string,unknown>]}>()
const { games, gameId, pitcherId, date, detail, loading, error, notice, mode, gameLink,
  selectedPitcher, pitchers, chooseGame, setMode, setPitcher, loadGames } = useBallparkGame(props, null)
</script>
<style scoped>
.game-bridge{display:grid;gap:16px}.toolbar,nav{display:flex;flex-wrap:wrap;gap:12px;align-items:end}label{display:grid;gap:6px;min-width:0}select,input,button{min-height:42px;padding:8px;border:1px solid #5b6a72;border-radius:6px;color:var(--color-foreground);background:var(--color-surface);font:inherit;max-width:100%}button{cursor:pointer}button[aria-pressed=true]{border-color:#ffb441;color:#ffb441}
</style>
