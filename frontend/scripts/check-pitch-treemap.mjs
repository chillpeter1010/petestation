// Source-only area/count checks; no browser or visual acceptance.
import fs from 'node:fs'
import assert from 'node:assert/strict'
import ts from 'typescript'
import {parse,compileTemplate,compileStyle} from '@vue/compiler-sfc'
const source=fs.readFileSync(new URL('../utils/pitchTreemap.ts',import.meta.url),'utf8')
const compiled=ts.transpileModule(source,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ES2022}}).outputText
const {buildPitchTreemap}=await import('data:text/javascript;base64,'+Buffer.from(compiled).toString('base64'))
const rows=[...Array.from({length:83},()=>({pitch_name:'Sinker',plate_x:null})),...Array.from({length:16},()=>({pitch_name:'Slider'})),{pitch_name:null}]
const tiles=buildPitchTreemap(rows)
assert.equal(tiles.reduce((n,t)=>n+t.count,0),100)
assert.equal(tiles.find(t=>t.key==='Unknown').count,1)
assert.deepEqual(buildPitchTreemap([]),[])
assert.deepEqual(buildPitchTreemap([...rows].reverse()),tiles,'Stable geometry for equivalent filtered populations')
for(const tile of tiles){
 assert.ok(Math.abs(tile.width*tile.height/(1000*280)-tile.rate)<1e-9)
 assert.ok(tile.x>=0&&tile.y>=0&&tile.x+tile.width<=1000+1e-9&&tile.y+tile.height<=280+1e-9)
 for(const other of tiles.filter(t=>t!==tile))assert.ok(Math.min(tile.x+tile.width,other.x+other.width)-Math.max(tile.x,other.x)<=1e-9||Math.min(tile.y+tile.height,other.y+other.height)-Math.max(tile.y,other.y)<=1e-9)
}
assert.equal(buildPitchTreemap(rows.filter(r=>r.pitch_name==='Slider'))[0].rate,1)
for(const path of ['components/charts/PitchCountTreemap.vue','components/batter/BatterPitchWorkspace.vue']){
 const sfc=parse(fs.readFileSync(new URL('../'+path,import.meta.url),'utf8'))
 assert.deepEqual(sfc.errors,[])
 assert.deepEqual(compileTemplate({source:sfc.descriptor.template.content,filename:path,id:'treemap-source',compilerOptions:{expressionPlugins:['typescript']}}).errors,[])
 for(const style of sfc.descriptor.styles)assert.deepEqual(compileStyle({source:style.content,filename:path,id:'treemap-source',scoped:true}).errors,[])
}
console.log('Treemap source PASS: all filtered pitches including missing coordinates/types, exact area proportions, no overlap, stable order, empty and independent subsets; templates/CSS compile. UI pending.')
