<template>
  <details class="model-panel" @toggle="opened=($event.target as HTMLDetailsElement).open"><summary>多元回歸與其他模型</summary>
    <template v-if="opened"><p>單季球員資料；同季描述性關聯。至少 max(30, 10×(X數量+1)) 個完整案例，最多八個 X。</p>
      <p v-if="capabilityError" role="alert">{{ capabilityError }}</p>
      <div class="model-controls"><label>模型<select v-model="method"><option v-for="option in methods?.methods || []" :key="option.key" :value="option.key">{{ option.label }}</option></select></label>
        <label>Y 結果<select v-model="target"><option v-for="metric in targets" :key="metric.key" :value="metric.key">{{ metric.label }} · {{ metric.unit }}</option></select></label>
        <label v-if="regularized">Alpha<input v-model.number="alpha" type="number" min="0.0001" max="1000" step="0.1"></label>
        <label v-if="glm">試驗數／暴露量<input :value="trials || '此Y沒有可用的成功數／分母配對'" readonly></label>
      </div>
      <label>搜尋 X 欄位<input v-model="search" type="search" placeholder="名稱、類別或單位"></label>
      <p>X 已選 {{ features.length }}/8：{{ features.map(key=>dataset.metrics.find(m=>m.key===key)?.label || key).join('、') }}</p>
      <div class="feature-picker"><label v-for="metric in featureOptions" :key="metric.key"><input type="checkbox" :checked="features.includes(metric.key)" :disabled="!features.includes(metric.key)&&features.length>=8" @change="toggle(metric.key)">{{ metric.label }} <small>{{ metric.unit }}</small></label></div>
      <div class="actions"><button type="button" :disabled="busy||!methods||!features.length||!target||(glm&&!trials)" @click="run">{{ busy?'估計中…':'執行模型' }}</button><button v-if="result" type="button" @click="exportResearch(result,`research-fit-${result.fit_id}.json`)">匯出結果</button></div>
      <p v-if="error" role="alert">{{ error }}</p>
      <template v-if="result"><p>有效 {{ result.diagnostics.n }}／候選 {{ result.diagnostics.candidates }}；排除 {{ result.diagnostics.excluded }} · MAE {{ format(result.diagnostics.mae) }} · RMSE {{ format(result.diagnostics.rmse) }} · R² {{ format(result.diagnostics.r_squared ?? result.diagnostics.r_squared_count_scale) }}<template v-if="result.diagnostics.adjusted_r_squared!=null"> · adjusted R² {{ format(result.diagnostics.adjusted_r_squared) }}</template></p>
        <p>{{ result.diagnostics.uncertainty }}</p><p v-if="result.diagnostics.pearson_dispersion!=null">Pearson dispersion：{{ format(result.diagnostics.pearson_dispersion) }} · {{ result.diagnostics.exposure_key }}</p>
        <div v-if="result.coefficients.length" class="table-scroll"><table><thead><tr><th>係數</th><th>估計</th><th>SE</th><th>95% CI</th><th>p-value</th><th>尺度</th></tr></thead><tbody><tr v-for="row in result.coefficients" :key="row.key"><th>{{ row.key }}</th><td>{{ format(row.estimate) }}</td><td>{{ format(row.std_error) }}</td><td>{{ format(row.ci_low) }} ～ {{ format(row.ci_high) }}</td><td>{{ format(row.p_value) }}</td><td>{{ row.scale }}</td></tr></tbody></table></div>
        <ModelDiagnosticsPlot :rows="result.observations" :role="dataset.scope.role" :year="dataset.scope.season" />
        <details><summary>排除與共線性診斷</summary><pre>{{ JSON.stringify({excluded:result.diagnostics.excluded_by_field,vif:result.diagnostics.vif,condition_number:result.diagnostics.condition_number},null,2) }}</pre></details>
        <p v-for="note in result.warnings" :key="note" class="note">{{ note }}</p>
      </template>
    </template>
  </details>
</template>
<script setup lang="ts">
import type {ResearchDataset} from '~/types/researchWorkbench'
import type {ResearchMethods,ModelMethod,ModelFitResult} from '~/types/researchModels'
import {exportResearch,researchError} from '~/types/researchModels'
import ModelDiagnosticsPlot from './ModelDiagnosticsPlot.vue'
const props=defineProps<{dataset:ResearchDataset}>(),api=useApi()
const opened=ref(false),methods=shallowRef<ResearchMethods|null>(null),capabilityError=ref(''),method=ref<ModelMethod>('ols'),target=ref(''),features=ref<string[]>([]),alpha=ref(1),search=ref(''),busy=ref(false),error=ref(''),result=shallowRef<ModelFitResult|null>(null)
let generation=0,controller:AbortController|undefined
const available=computed(()=>props.dataset.metrics.filter(m=>m.kind!=='metadata'&&props.dataset.rows.some(r=>r.values[m.key]?.status==='available')))
const glm=computed(()=>['binomial','poisson','negative_binomial'].includes(method.value)),regularized=computed(()=>['ridge','elastic_net','spline'].includes(method.value))
const targets=computed(()=>glm.value?available.value.filter(m=>methods.value?.count_pairs[m.key]&&available.value.some(n=>n.key===methods.value?.count_pairs[m.key])):available.value)
const trials=computed(()=>glm.value?methods.value?.count_pairs[target.value]||null:null)
const featureOptions=computed(()=>available.value.filter(m=>m.key!==target.value&&m.key!==trials.value&&(!search.value||`${m.key} ${m.label} ${m.category} ${m.unit}`.toLowerCase().includes(search.value.toLowerCase())||features.value.includes(m.key))))
function toggle(key:string){features.value=features.value.includes(key)?features.value.filter(k=>k!==key):features.value.length<8?[...features.value,key]:features.value}
watch(opened,async value=>{if(value&&!methods.value)try{methods.value=await api.researchMethods()}catch(e){capabilityError.value=researchError(e,'模型目錄載入失敗，請收合後重開。')}})
watch([targets,()=>props.dataset.dataset_version],()=>{if(!targets.value.some(m=>m.key===target.value))target.value=targets.value.find(m=>['woba','xwoba','era','so','strikeouts'].includes(m.key))?.key||targets.value[0]?.key||'';features.value=features.value.filter(k=>available.value.some(m=>m.key===k)&&k!==target.value&&k!==trials.value);if(!features.value.length)features.value=available.value.filter(m=>['avg_ev','local_k_pct','avg_velocity','whiff_rate','chase_rate'].includes(m.key)&&m.key!==target.value).slice(0,3).map(m=>m.key)},{immediate:true})
watch([target,trials],()=>features.value=features.value.filter(k=>k!==target.value&&k!==trials.value))
watch(()=>JSON.stringify([props.dataset.dataset_version,props.dataset.rows.map(r=>r.observation_id),features.value,target.value,method.value,alpha.value]),()=>{++generation;controller?.abort();busy.value=false;result.value=null;error.value=''},{flush:'sync'})
async function run(){if(!features.value.length)return;const ticket=++generation;controller?.abort();controller=new AbortController();busy.value=true;error.value='';result.value=null;try{const next=await api.researchFit({role:props.dataset.scope.role,year:props.dataset.scope.season,dataset_version:props.dataset.dataset_version,observation_ids:props.dataset.rows.map(r=>r.observation_id),feature_keys:[...features.value],target_key:target.value,method:method.value,alpha:alpha.value,trials_key:trials.value},controller.signal);if(ticket===generation)result.value=next}catch(e){if(ticket===generation)error.value=researchError(e,'模型估計失敗，請調整資料或重試。')}finally{if(ticket===generation)busy.value=false}}
const format=(value:unknown)=>value!==null&&value!==undefined&&Number.isFinite(Number(value))?Number(value).toPrecision(4):'—'
onBeforeUnmount(()=>{++generation;controller?.abort()})
</script>
<style scoped>
.model-panel table{font-size:14px}.model-panel .feature-picker label{font-size:14px}
.model-panel{border-top:1px solid var(--color-border);padding-top:18px;margin-top:18px;min-width:0;max-width:100%;display:block}summary{cursor:pointer;font-weight:750;font-size:17px}p{font-size:13px;line-height:1.6}.model-controls{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}label{display:grid;gap:6px;font-size:13px}input,select,button{min-width:0;min-height:38px;border:1px solid var(--color-border);border-radius:7px;background:var(--color-background);color:var(--color-text);padding:7px;font:inherit}.feature-picker{max-height:220px;overflow:auto;display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:9px;border:1px solid var(--color-border);padding:12px;margin:12px 0}.feature-picker label{display:flex;align-items:center;gap:6px}.feature-picker input{min-height:0;accent-color:var(--color-primary)}small,.note{color:var(--color-muted-text)}.actions{display:flex;gap:10px;margin-top:12px}button{cursor:pointer;background:var(--color-primary);color:var(--color-on-primary)}button:disabled{opacity:.5;cursor:not-allowed}.table-scroll{overflow-x:auto;max-width:100%}table{min-width:720px;width:100%;border-collapse:collapse;font-size:13px}th,td{padding:9px;border-bottom:1px solid var(--color-border);text-align:left}pre{overflow:auto;max-width:100%}
</style>
