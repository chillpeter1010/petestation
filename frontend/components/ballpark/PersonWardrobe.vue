<template>
  <aside class="wardrobe" aria-label="人物試穿">
    <div class="modes" role="group" aria-label="試穿項目">
      <button type="button" :aria-pressed="!appearance" @click="appearance = false">球衣裝備</button>
      <button type="button" :aria-pressed="appearance" @click="appearance = true">人物外觀</button>
    </div>
    <div class="options">
      <template v-if="!appearance">
        <label>球隊配色
          <select v-model="look.team">
            <option value="">DaPeter</option>
            <option v-for="t in MLB_TEAMS" :key="t.id" :value="t.code">{{ t.code }} · {{ t.name }}</option>
          </select>
        </label>
        <div class="pair" role="group" aria-label="主客場">
          <button v-for="away in [false,true]" :key="String(away)" type="button" :aria-pressed="look.away === away"
            @click="look.away = away">{{ away ? '客場' : '主場' }}</button>
        </div>
        <div class="pair">
          <label>球褲<select v-model="look.longPants"><option :value="false">高筒襪</option><option :value="true">長褲</option></select></label>
          <label>球鞋<select v-model="look.shoes">
            <option value="team">隊色</option><option value="white">白色</option><option value="black">黑色</option>
          </select></label>
        </div>
        <label class="check"><input v-model="look.stripes" type="checkbox">直條紋</label>
      </template>
      <template v-else>
        <div class="pair">
          <label>臉型<select v-model="look.face"><option v-for="(name,i) in faces" :key="name" :value="i">{{ name }}</option></select></label>
          <label>體型<select v-model="look.build"><option v-for="(name,i) in builds" :key="name" :value="i">{{ name }}</option></select></label>
        </div>
        <div class="swatches" role="group" aria-label="膚色">
          <span>膚色</span>
          <button v-for="(color,i) in tones" :key="color" type="button" :aria-label="'膚色 ' + (i+1)"
            :aria-pressed="look.tone === i" :style="{ background: color }" @click="look.tone = i" />
        </div>
        <div class="pair">
          <label>髮型<select v-model="look.hair"><option v-for="(name,i) in cuts" :key="name" :value="i">{{ name }}</option></select></label>
          <label>鬍鬚<select v-model="look.beard"><option v-for="(name,i) in beards" :key="name" :value="i">{{ name }}</option></select></label>
        </div>
        <div class="swatches" role="group" aria-label="髮色與鬍色">
          <span>髮色</span>
          <button v-for="(color,i) in hairColors" :key="color" type="button" :aria-label="['黑','深棕','紅棕','金棕','銀灰'][i]"
            :aria-pressed="look.hairColor === i" :style="{ background: color }" @click="look.hairColor = i" />
        </div>
      </template>
      <label class="check"><input v-model="look.cap" type="checkbox">戴球帽</label>
      <details v-if="appearance">
        <summary>五官微調</summary>
        <label v-for="control in features" :key="control.key" class="detail">
          {{ control.name }}
          <input v-model.number="look[control.key]" type="range" min="-100" max="100" step="5">
          <output>{{ look[control.key] }}</output>
        </label>
      </details>
    </div>
    <div class="save">
      <span role="status">{{ message }}</span>
      <div class="actions">
        <button type="button" :disabled="saving" @click="$emit('reset')">恢復預設</button>
        <button v-if="saved" type="button" :disabled="saving || !dirty" @click="$emit('undo')">取消變更</button>
        <button type="button" class="primary" :disabled="!canSave || saving || (saved && !dirty)" @click="$emit('save')">
          {{ saving ? '儲存中…' : saved ? '儲存外觀' : recovery ? '覆寫存檔' : '建立角色' }}
        </button>
      </div>
    </div>
  </aside>
</template>

<script setup lang="ts">
import { MLB_TEAMS } from '~/config/mlbTeams'
import { beards, builds, cuts, faces, hairColors, tones, type Look } from './runtime/plaza/look'

const look = defineModel<Look>({ required: true })
defineProps<{ saved: boolean; saving: boolean; dirty: boolean; canSave: boolean; recovery: boolean; message: string }>()
defineEmits<{ reset: []; undo: []; save: [] }>()
const appearance = ref(false)
const features = [
  { key: 'eyes', name: '眼距' }, { key: 'brow', name: '眉高' },
  { key: 'nose', name: '鼻高' }, { key: 'cheek', name: '顴骨' },
  { key: 'mouth', name: '嘴寬' }, { key: 'jaw', name: '下顎' }
] as const
</script>

<style scoped>
.wardrobe {
  display: flex;
  flex-direction: column;
  color: #f3f3f3;
  background: #0c0e0f;
  border: 1px solid #303737;
  border-radius: 8px;
  min-height: 0;
  font-size: 14px;
  color-scheme: dark;
}
.modes, .pair, .actions, .check, .swatches, .detail { display: flex; align-items: center; gap: 10px; }
.modes { border-bottom: 1px solid #303737; gap: 0; }
.options { flex: 1; display: grid; gap: 16px; padding: 18px 16px; overflow: auto; align-content: start; }
button, input, select {
  background: #171b1d;
  border: 1px solid #41484a;
  border-radius: 6px;
  padding: 9px;
  color: white;
  font: inherit;
  accent-color: #f3a22c;
}
button, select, summary, .check, input[type=range] { cursor: pointer; }
select { width: 100%; min-width: 0; display: block; margin-top: 6px; box-sizing: border-box; }
input[type=checkbox] { margin: 0; width: 17px; height: 17px; }
.pair > *, .modes button { flex: 1; min-width: 0; }
button[aria-pressed=true] { border-color: var(--gold); color: var(--gold); }
.modes button { background: transparent; font-weight: 800; padding-block: 14px; border: 0; border-bottom: 2px solid transparent; border-radius: 0; }
.modes button[aria-pressed=true] { border-bottom-color: var(--gold); }
.swatches { gap: 8px; flex-wrap: wrap; }
.swatches button { width: 26px; height: 26px; padding: 0; border-radius: 50%; }
.swatches button[aria-pressed=true] { outline: 2px solid #f3a22c; outline-offset: 2px; }
.detail { margin-top: 12px; }
.detail input { min-width: 0; flex: 1; padding: 0; }
output { width: 4ch; font-variant-numeric: tabular-nums; text-align: right; }
.save { border-top: 1px solid #303737; padding: 10px 12px; color: #ccd3d6; font-size: 13px; }
.actions { margin-top: 8px; gap: 6px; flex-wrap: wrap; }
.actions .primary { margin-left: auto; background: var(--gold); color: #101214; font-weight: 800; }
button:disabled { opacity: .55; cursor: default; }
:focus-visible, .swatches button:focus-visible { outline: 3px solid #ffdc85; outline-offset: 2px; }
button:hover, select:hover { border-color: var(--gold); }
@media (max-width: 840px) {
  .options { overflow: visible; gap: 12px; }
}
</style>
