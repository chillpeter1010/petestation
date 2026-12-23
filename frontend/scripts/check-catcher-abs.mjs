// Source/data checks only. No server, graphics context, browser or DOM.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { gunzipSync } from 'node:zlib'
import ts from 'typescript'

function moduleUrl(name, deps={}) {
  const source=fs.readFileSync(new URL('../utils/'+name+'.ts',import.meta.url),'utf8')
  const js=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.ES2022,target:ts.ScriptTarget.ES2022}})
    .outputText.replace(/from ['"]([^'"]+)['"]/g,(_,path)=>'from '+JSON.stringify(deps[path]))
  return 'data:text/javascript;base64,'+Buffer.from(js).toString('base64')
}
const board=moduleUrl('leaderboardDisplay',{'~/utils/performanceColor':moduleUrl('performanceColor')})
const {absRanks,absSituation,absTotals,absZones,initialAbsFilters}=await import(moduleUrl('catcherAbs',{'./leaderboardDisplay':board}))
for(const [year,n,won,cn,cw] of [[2025,9342,4628,4833,2599],[2026,5009,2660,2574,1522]]){
  const bytes=fs.readFileSync(new URL('../../backend/app/data/catcher_abs/'+year+'.json.gz',import.meta.url))
  const {rows,reference}=JSON.parse(gunzipSync(bytes))
  assert.equal(new Set(rows.map(r=>[r.game,r.pa,r.pitch].join('/'))).size,n)
  assert.equal(absTotals(rows).won,won)
  assert.equal(reference.n,year===2026?n:25000)
  const filters=initialAbsFilters(), catchers=absSituation(rows,filters)
  assert.deepEqual(absTotals(catchers),{n:cn,won:cw,rate:100*cw/cn})
  const zones=absZones(catchers)
  assert.ok(zones.top>zones.bottom)
  for(const panel of zones.panels)assert.equal(panel.cells.reduce((sum,x)=>sum+x.n,0),panel.points.length)
  const ranks=absRanks(catchers,true,1)
  assert.equal(ranks.reduce((s,r)=>s+r.n,0),cn)
  assert.ok(ranks.every(r=>r.pr>=0 && r.pr<=100))
  const selected=absSituation(rows,{...filters,player:String(ranks[0].player_id),team:ranks[0].team})
  assert.deepEqual(absRanks(selected,true,1),ranks)
  const subset=absSituation(rows,{...filters,role:'defense',bases:'0',outs:'0',types:['Slider']})
  assert.ok(subset.length && subset.every(r=>r.role!=='batter'&&!r.bases&&!r.outs&&r.type==='Slider'))
  const tie=absRanks([catchers[0],{...catchers[0],id:-1}],true,1)
  assert.deepEqual(tie.map(r=>r.pr),[50,50])
  assert.equal(absTotals([]).rate,null)
  console.log(year,n,'challenges,',cn,'catcher calls,',cw,'overturned. Filters, zone bins and PR passed.')
}
