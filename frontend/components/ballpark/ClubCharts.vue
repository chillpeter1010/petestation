<template>
  <section class="charts">
    <label>榜單
      <select v-model="selected">
        <option v-for="item in sources" :key="item.id" :value="item.id">{{ item.title }}</option>
      </select>
    </label>
    <p>{{ source.scope }} · 每月更新一次快照</p>
    <p>榜單僅供查閱。商業錄音未開放站內播放，外站可能需要訂閱。</p>
    <a :href="source.url" target="_blank" rel="noopener noreferrer">{{ source.link }} ↗</a>
    <button :disabled="busy" @click="refresh">重新讀取</button>
    <p role="status">{{ message }}</p>
    <template v-if="chart?.rows.length">
      <p>{{ chart.period==='week'?'週榜快照':'月榜' }}　{{ chart.start }} – {{ chart.end }}　更新於 {{ chart.updated }}</p>
      <ol>
        <li v-for="row in chart.rows" :key="row.rank">{{ row.title }}　<span>{{ row.artist }}</span></li>
      </ol>
    </template>
  </section>
</template>

<script setup lang="ts">
type Chart={
  id:string; status:'current'|'stale'|'invalid'|'restricted'|'unavailable'
  period?:'week'|'month'; start?:string; end?:string; updated?:string
  rows:{rank:number;title:string;artist:string}[]
}
const sources=[
  {id:'hot100',title:'Billboard Hot 100',scope:'美國地區榜 · 100 首',link:'前往 Billboard',url:'https://www.billboard.com/charts/hot-100/'},
  ...['華語','日語','韓語'].map((name,i)=>({id:['mandarin','japanese','korean'][i],
    title:'KKBOX '+name+'前 20',scope:'台灣市場 · '+name+'分類',link:'前往 KKBOX 選擇'+name+'單曲榜',
    url:'https://kma.kkbox.com/charts/weekly/song?terr=tw&lang=tc'}))
]
const messages={
  current:'',stale:'本月更新未完成，目前顯示上月仍在授權期的快照。',
  invalid:'榜單資料異常，暫停顯示。',restricted:'站內展示授權無效或已到期。',
  unavailable:'尚無獲授權的站內快照，可前往官方榜單。'
}
const selected=ref('hot100'), charts=shallowRef<Chart[]>([]), busy=ref(false)
const source=computed(()=>sources.find(s=>s.id===selected.value)!)
const chart=computed(()=>charts.value.find(c=>c.id===selected.value))
const message=computed(()=>busy.value?'正在讀取榜單…':chart.value?messages[chart.value.status]:'更新失敗，可重試或前往官方榜單。')
const config=useRuntimeConfig()
let request:AbortController|undefined
async function refresh() {
  request?.abort()
  const controller=request=new AbortController()
  busy.value=true
  charts.value=[]
  try {
    const data=await $fetch<{version:number;charts:Chart[]}>(config.public.apiBase+'/ballpark/music-charts',
      {credentials:'include',signal:controller.signal,retry:0,timeout:8000})
    if(request===controller && data.version===1 && Array.isArray(data.charts)) charts.value=data.charts
  } catch { /* The status text and official links remain available. */ }
  finally { if(request===controller) busy.value=false }
}
onMounted(refresh)
onBeforeUnmount(()=>{request?.abort();request=undefined})
</script>

<style scoped>
.charts{line-height:1.6;font-size:14px;overflow-wrap:anywhere}
select,button{padding:9px;margin-left:8px;background:#111c21;border:1px solid #73908e;border-radius:6px;color:white}
a{color:#ffd489}
ol{padding-left:40px;font-variant-numeric:tabular-nums}
li{padding:8px;border-top:1px solid #ffffff26}
li::marker{color:#ffd489}
span{color:#bdd1cb}
</style>
