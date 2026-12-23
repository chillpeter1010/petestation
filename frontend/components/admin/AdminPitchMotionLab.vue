<template>
  <section id="motion-lab" class="lab" aria-labelledby="lab-title">
    <header>
      <div><small>2026　/　PITCHING MOTION LAB</small><h2 id="lab-title">投球動作學習</h2></div>
      <button @click="refresh">重新整理</button>
    </header>
    <p v-if="error" role="alert">{{ error }}</p>
    <div class="players">
      <button v-for="p in players" :key="p.id" :aria-pressed="pid===p.id" @click="select(p.id)">
        <strong>{{ p.name }}</strong>
        <span>{{ labels[p.status] || p.status }} · {{ p.done }} / {{ p.target }}</span>
        <progress :value="p.done" :max="p.target" />
      </button>
    </div>
    <template v-if="job">
      <div class="buttons">
        <select v-model.number="size" aria-label="抽樣上限" :disabled="job.running">
          <option v-for="n in [10,25,50,100,0]" :key="n" :value="n">{{ n ? n+' 球' : '各球種 15%' }}</option>
        </select>
        <button class="primary" :disabled="pending || job.running || (job.done>0 && (size||job.budget)<=job.done)" @click="control('start')">
          {{ job.done ? '擴大抽樣' : '開始學習' }}
        </button>
        <button :disabled="pending || !job.running" @click="control('pause')">本球後暫停</button>
        <button :disabled="pending || job.running || !['paused','interrupted','failed'].includes(job.status)" @click="control('resume')">續跑</button>
        <button :disabled="pending || job.running || !job.items.some(i=>i.reason==='failed')" @click="control('retry')">重試失敗球</button>
      </div>
      <p v-if="job.error" role="alert">{{ job.error }}</p>
      <p v-if="job.current">處理中　{{ identity(job.current) }}</p>
      <p>球季候選 {{ job.available }} 球 · 15% 上限 {{ job.budget }} 球。保留 9 月場次做驗證。只分析中外野轉播，二維標點仍需人工核對。</p>
      <div class="stats">
        <div><small>已處理</small><b>{{ job.done }}</b></div>
        <div><small>抬腿片段</small><b>{{ job.report.events }}</b></div>
        <div><small>伸臂候選</small><b>{{ job.report.arms }}</b></div>
        <div><small>保留驗證球</small><b>{{ job.done-job.report.fit }}</b></div>
      </div>
      <header>
        <h3>跨場估計與驗證</h3>
        <select v-model="kind" aria-label="球種" @change="focus=undefined"><option value="">所有球種</option>
          <option v-for="(_,k) in job.report.byKind" :key="k" :value="k">{{ k }}</option>
        </select>
      </header>
      <div class="scroll"><table>
        <thead><tr><th>指標</th><th>中位數</th><th>採用 / 估計場次</th><th>中位絕對偏差</th><th>驗證場次</th><th>平均絕對誤差</th><th>門檻</th></tr></thead>
        <tbody><tr v-for="(m,k) in metrics" :key="k">
          <th>{{ metricNames[k] }}</th><td>{{ m.value ?? '—' }}</td><td>{{ m.retained }} / {{ m.games }}</td><td>{{ m.mad ?? '—' }}</td>
          <td>{{ m.checks }}</td><td>{{ m.mae ?? '—' }}</td><td :class="{ok:m.stable}">{{ m.stable?'達標':'待補' }} · {{ m.limit }}</td>
        </tr></tbody>
      </table></div>
      <p>回落取雙腳踝接近同高，伸臂取連續外伸候選格。兩者都不是實測事件。每項至少 5 場估計、2 場驗證，保留率至少 70%，偏差和誤差都須在表列門檻內。</p>
      <details v-if="job.errors.length"><summary>下載與處理異常 · {{ job.errors.length }}</summary>
        <p v-for="(e,i) in job.errors" :key="i">{{ e.id }} · {{ e.reason }}</p>
      </details>
      <h3>逐球複核</h3>
      <div class="review">
        <div class="clips">
          <button v-for="i in job.items.filter(i=>!kind||i.pitch.kind===kind)" :key="i.pitch.id" :aria-pressed="focus?.pitch.id===i.pitch.id"
            :disabled="i.reason==='failed'" @click="inspect(i)">
            <strong>{{ identity(i.pitch) }}</strong>
            <span>{{ i.pitch.split==='check'?'驗證':'估計' }} · {{ labels[i.reason] }} · 手臂標點 {{ i.armFrames??0 }}/{{ i.scanned??0 }}</span>
          </button>
        </div>
        <div v-if="focus">
          <a :href="focus.pitch.url" target="_blank" rel="noopener">{{ identity(focus.pitch) }} · MLB 原片 ↗</a>
          <div class="film">
            <video :key="focus.pitch.id" ref="video" :src="clip(focus,'video')" controls playsinline preload="metadata"
              crossorigin="use-credentials" @timeupdate="sync" @seeked="sync" @pause="sync" @play="sync" />
            <svg v-if="points && (mark || legs.length)" :viewBox="'0 0 '+points.size.join(' ')" aria-hidden="true">
              <circle v-for="(pt,i) in legs" :key="'leg'+i" :cx="pt[0]" :cy="pt[1]" r="5" fill="#ffd067" stroke="#131c26"/>
              <polyline v-if="mark" :points="mark.map(pt=>pt.join(',')).join(' ')" fill="none" stroke="#47ebcd" stroke-width="3"/>
              <circle v-for="(pt,i) in mark||[]" :key="i" :cx="pt[0]" :cy="pt[1]" r="5" fill="#47ebcd" stroke="#131c26"/>
            </svg>
          </div>
          <div v-if="points" class="buttons">
            <button v-if="focus.event" @click="seek(focus.event.lift)">抬腿</button>
            <button v-if="focus.event" @click="seek(focus.event.ankleReturn)">回落</button>
            <button v-if="focus.armFrame!=null" @click="seek(focus.armFrame/points.fps)">伸臂</button>
            <button @click="step(-1)">前一格</button><button @click="step(1)">下一格</button>
            <a :href="clip(focus,'points')" target="_blank" rel="noopener">標點 JSON ↗</a>
          </div>
          <p>暫停時金點標示抽樣格的髖、膝、踝，綠點標示投球側肩、肘、腕。缺值留空。{{ focus.pitch.hand }} 投 · 臂角 {{ focus.pitch.slot??'—' }}° · Extension {{ focus.pitch.extension??'—' }} ft</p>
        </div>
        <p v-else>選擇一球，檢查原片身分、投球時段與標點。</p>
      </div>
      <details v-if="job.versions.length">
        <summary>數值版本 · {{ job.active ? '已採用 '+job.active.slice(0,8) : '尚未採用' }}</summary>
        <p>採用範圍限後台統計，遊戲仍使用通用骨架。選擇先前版本可回退。</p>
        <div class="buttons">
          <select v-model="version" aria-label="版本" @change="loadVersion">
            <option value="">選擇版本</option>
            <option v-for="v in job.versions" :key="v" :value="v">{{ v.slice(0,8) }}</option>
          </select>
          <span v-if="revision">{{ revision.count }} 球 · {{ revision.stable?'達標':'待補樣本' }}</span>
          <label><input v-model="reviewed" type="checkbox"> 已核對原片與標點</label>
          <button :disabled="pending || job.running || !reviewed || !revision?.stable || revision.version!==version || version===job.active" @click="approve">採用統計版本</button>
        </div>
      </details>
    </template>
  </section>
</template>

<script setup lang="ts">
type Pitch={id:string;url:string;date:string;game:number;pa:number;pitch:number;kind:string;hand:string;extension:number|null;slot:number|null;split:string}
type Item={pitch:Pitch;reason:string;armFrames?:number;scanned?:number;event?:{lift:number;ankleReturn:number};armFrame?:number}
type Metric={games:number;checks:number;retained:number;value:number|null;mad:number|null;mae:number|null;stable:boolean;limit:number}
type Report={version:string;count:number;stable:boolean;fit:number;events:number;arms:number;metrics:Record<string,Metric>;byKind:Record<string,Record<string,Metric>>}
type Player={id:number;name:string;status:string;running:boolean;target:number;done:number;available:number;budget:number}
type Job=Player&{error?:string;current?:Pitch;report:Report;items:Item[];errors:{id:string;reason:string}[];versions:string[];active:string|null}
type Points={fps:number;size:number[];frames:{frame:number;xy:number[][];conf:number[]}[];arms:{frame:number;arm:{pixels:number[][]}|null}[]}
const labels:Record<string,string>={idle:'未開始',starting:'準備中',landmarks:'辨識中',checkpoint:'已存檔',download:'下載中',review:'待複核',paused:'已暫停',pausing:'暫停中',interrupted:'可續跑',failed:'失敗',ambiguous:'多段候選',partial:'部分標點',candidate:'伸臂候選','no-continuous-lift':'抬腿不完整'}
const metricNames:Record<string,string>={liftToReturn:'抬腿至回落（秒）',ankleRiseTorso:'踝高差 / 軀幹長',liftToArm:'抬腿至伸臂（秒）',upperArm2D:'上臂投影角（°）'}
const api=String(useRuntimeConfig().public.apiBase)+'/admin/motion-lab'
const request=$fetch.create({credentials:'include',cache:'no-store',retry:0})
const players=ref<Player[]>([]), pid=ref(805299), job=ref<Job>(), size=ref(25), kind=ref('')
const pending=ref(false),error=ref(''),focus=ref<Item>(),video=ref<HTMLVideoElement>(),points=ref<Points>(),mark=ref<number[][]|null>(null)
const version=ref(''),revision=ref<Report>(),reviewed=ref(false)
const legs=ref<number[][]>([])
const metrics=computed(()=>job.value && (kind.value?job.value.report.byKind[kind.value]:job.value.report.metrics))
const identity=(p:Pitch)=>p.date.slice(5,10)+' · PA '+p.pa+' P'+p.pitch+' · '+p.kind
const clip=(i:Item,k:string)=>api+'/'+pid.value+'/clip/'+i.pitch.id+'/'+k
let timer:ReturnType<typeof setTimeout>,serial=0,closed=false
async function refresh(){
  const token=++serial
  clearTimeout(timer)
  try{
    const [all,data]=await Promise.all([request<Player[]>(api),request<Job>(api+'/'+pid.value)])
    if(token!==serial)return
    players.value=all; job.value=data
  }catch{if(token===serial)error.value='讀取失敗，請確認後台連線。'}
  finally{if(!closed && token===serial)timer=setTimeout(refresh,players.value.some(p=>p.running)?5000:30000)}
}
function select(id:number){
  pid.value=id;job.value=undefined;kind.value='';focus.value=undefined;error.value=''
  version.value='';revision.value=undefined;reviewed.value=false;void refresh()
}
async function post(path:string,body:Record<string,unknown>){
  pending.value=true;error.value=''
  try{await request(path,{method:'POST',body});await refresh()}
  catch{error.value='操作未完成，請確認工作狀態與版本。'}
  finally{pending.value=false}
}
function control(action:string){return post(api+'/'+pid.value,{action,size:size.value})}
async function inspect(i:Item){
  focus.value=i;mark.value=null;legs.value=[];points.value=undefined
  try{
    const data=await request<{pose:Points}>(clip(i,'points'))
    if(focus.value?.pitch.id===i.pitch.id)points.value=data.pose
  }catch{error.value='無法讀取標點'}
}
function sync(){
  const v=video.value,p=points.value
  mark.value=v?.paused && p ? p.arms.find(a=>a.frame===Math.round(v.currentTime*p.fps))?.arm?.pixels??null : null
  const body=v?.paused && p ? p.frames.find(a=>a.frame===Math.round(v.currentTime*p.fps)) : undefined
  legs.value=body ? [23,24,25,26,27,28].filter(i=>body.conf[i]>=.45).map(i=>body.xy[i]) : []
}
function seek(t:number){if(video.value){video.value.pause();video.value.currentTime=Math.max(0,t)}}
function step(d:number){if(video.value && points.value)seek(video.value.currentTime+d/points.value.fps)}
async function loadVersion(){
  reviewed.value=false;revision.value=undefined
  const id=pid.value,rev=version.value
  if(!rev)return
  try{
    const data=await request<Report>(api+'/'+id+'/versions/'+rev)
    if(id===pid.value && rev===version.value)revision.value=data
  }catch{error.value='版本不可用'}
}
async function approve(){
  await post(api+'/'+pid.value+'/versions/'+version.value,{reviewed:reviewed.value,previous:job.value?.active})
  reviewed.value=false
}
onMounted(refresh)
onBeforeUnmount(()=>{closed=true;serial++;clearTimeout(timer)})
</script>

<style scoped>
.lab{--line:#354956;--accent:#8be8cb;border:1px solid var(--line);border-radius:18px;background:#0d1b26;color:#f2f6fc;padding:clamp(12px,2vw,26px);margin-top:18px;scroll-margin-top:24px;min-width:0}
header,.buttons{display:flex;align-items:center;flex-wrap:wrap;gap:10px}
header{justify-content:space-between}
h2,h3,p{margin:8px 0 14px}
small,a,.ok{color:var(--accent)}
p,span{font-size:13px;color:#b5c8d5;line-height:1.7;overflow-wrap:anywhere}
button,select{font:inherit;font-size:13px;color:inherit;cursor:pointer;padding:10px 12px;background:#152837;border:1px solid var(--line);border-radius:9px}
button:hover,button[aria-pressed=true]{border-color:var(--accent);background:#1a3a42}
button:disabled{opacity:.43;cursor:default}
.primary{background:var(--accent);color:#0a2631;font-weight:bold}
.primary:hover{color:white}
.players,.stats,.review{display:grid;gap:12px;margin:14px 0;grid-template-columns:repeat(3,minmax(0,1fr))}
.players button,.clips button{display:grid;text-align:left;gap:5px}
progress{width:100%;height:7px;accent-color:var(--accent)}
.stats{grid-template-columns:repeat(4,minmax(0,1fr));background:#142736;border-radius:12px;padding:15px}
.stats b{display:block;font-size:26px;font-variant-numeric:tabular-nums}
.review{grid-template-columns:minmax(220px,1fr) minmax(0,2fr)}
.clips,.scroll{overflow:auto}
.clips{display:grid;align-content:start;gap:7px;max-height:420px}
table{width:100%;border-collapse:collapse;font-size:13px;white-space:nowrap;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:10px;border-bottom:1px solid var(--line)}
details{padding:14px 0;border-top:1px solid var(--line)}
summary{cursor:pointer}
.film{position:relative;margin:10px 0}
video,svg{width:100%;display:block}
svg{position:absolute;inset:0;height:100%;pointer-events:none}
[role=alert]{color:#ffac8d}
@media(max-width:760px){.players,.review{grid-template-columns:minmax(0,1fr)}.stats{grid-template-columns:repeat(2,1fr)}.clips{max-height:200px}}
</style>
