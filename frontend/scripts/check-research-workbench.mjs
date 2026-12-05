import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import ts from 'typescript'
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
function load(name, dependencies = {}) {
  const source = fs.readFileSync(path.join(root, name), 'utf8')
  const code = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText
  const exports = {}
  new Function('exports', 'require', code)(exports, id => { if (!(id in dependencies)) throw Error(id); return dependencies[id] })
  return exports
}
const math = load('utils/linearRegression.ts')
const research = load('utils/researchWorkbench.ts', { './linearRegression': math })
const adapters = load('utils/batterResearchAdapter.ts')
const photos = load('utils/playerHeadshots.ts')
const metric = key => ({ key, kind: 'rate', minimum_support: 1, unit: 'native' })
const cell = (value, status = 'available') => ({ value, status, supported_n: 10, reason: null })
const rows = values => values.map(([x, y], i) => ({ observation_id: String(i), player_id: i+1, name: `Player ${i}`, teams: ['X'], values: { x: cell(x), y: cell(y) } }))
const x = metric('x'), y = metric('y')
const exact = research.fitResearch(rows([[1,3],[2,5],[3,7],[4,9]]), x, y)
assert.equal(exact.n, 4); assert.equal(exact.slope, 2); assert.equal(exact.intercept, 1); assert.equal(exact.rSquared, 1); assert.equal(exact.pValue, 0)
const reference = research.fitResearch(rows([[1,2],[2,1],[3,4],[4,3],[5,5]]), x, y)
assert.ok(Math.abs(reference.correlation-.8)<1e-12); assert.ok(Math.abs(reference.pValue-.1040880387)<1e-8)
const ties = research.fitResearch(rows([[1,3],[2,3],[3,7]]), x, y)
assert.ok(Math.abs(ties.spearman-Math.sqrt(.75))<1e-12)
assert.equal(research.fitResearch(rows([[1,2],[1,3],[1,4]]), x, y), null)
assert.equal(research.fitResearch(rows([[1,2],[2,2],[3,2]]), x, y), null)
assert.equal(research.fitResearch(rows([[1,2],[2,3]]), x, y), null)
assert.equal(research.fitResearch(rows([[1,2],[2,3],[3,4]]), x, x), null)
const missing = rows([[0,1],[null,2],[3,Infinity],[4,5]])
missing[3].values.y.status = 'stale'
const cases = research.regressionCases(missing, x, y)
assert.equal(cases.total,4); assert.equal(cases.xValid,3); assert.equal(cases.yValid,2); assert.equal(cases.points.length,1); assert.equal(cases.points[0].x,0)
assert.equal(cases.reasons.invalid_value,2); assert.equal(cases.reasons.stale,1)
assert.equal(research.researchValue(missing[0], { ...x, kind: 'metadata' }), null)
const many = rows(Array.from({length:250},(_,i)=>[i, i<200 ? i*2 : i*4]))
assert.equal(research.fitResearch(many,x,y).n,250)
assert.notEqual(research.fitResearch(many,x,y).slope,research.fitResearch(many.slice(0,200),x,y).slope)
const dataset = { dataset_version: 'v1', scope_id: 'season' }
assert.notEqual(research.researchSignature(dataset,many,'x','y'),research.researchSignature({...dataset,dataset_version:'v2'},many,'x','y'))
assert.notEqual(research.researchSignature(dataset,many,'x','y'),research.researchSignature(dataset,many.slice(1),'x','y'))
assert.equal(research.researchFormat(.2, {scale:'fraction_1'}),'20.0%')
const option = { key:'x',label:'X',unit:'mph',population:'swings',description:'same API values' }
const legacyRow = {batter_id:1,name:'Test',team:'X',axis_metrics:{x:72.321},axis_samples:{x:23}}
const legacy = {year:2026,selected_pitch_types:['FF'],pitcher_hand:'R',stuff_bin:'115_plus',minimum_pitches:25,data_updated_at:'2026-09-01',filters:{axis_options:[option]},leaderboard:[legacyRow]}
const adapted = adapters.stuffResearchDataset(legacy)
assert.equal(adapted.rows[0].values.x.value,72.321); assert.equal(adapted.rows[0].values.x.supported_n,23)
assert.equal(adapted.scope.filters.stuff_bin,'115_plus')
const timing = adapters.timingResearchDataset({ ...legacy, data_mode:'summary', pitch_group:'all', pitch_type:'All', batter_side:'All',batter_team:'All',pitcher_team:'All',minimum_swings:25,minimum_plate_appearances:50,warnings:[] })
assert.ok(!('stuff_bin' in timing.scope.filters))
const manifest={mlb_shared_placeholder:true,players:{1:{url:'https://a.espncdn.com/1.png'}}}
assert.deepEqual(photos.playerHeadshotSources(1,160,manifest),['https://a.espncdn.com/1.png'])
assert.deepEqual(photos.playerHeadshotSources(2,160,manifest),[])
assert.deepEqual(photos.playerHeadshotSources(null,160,manifest),[])
assert.equal(photos.playerHeadshotSources(1,160,{...manifest,mlb_shared_placeholder:false}).length,2)
const scatterSources = photos.playerScatterHeadshotSources(1,{...manifest,players:{1:{url:'https://a.espncdn.com/i/headshots/mlb/players/full/123.png'}}})
assert.ok(scatterSources[0].includes('/combiner/i?img=/i/headshots/mlb/players/full/123.png&w=80&h=80'))
assert.equal(scatterSources[1],'https://a.espncdn.com/i/headshots/mlb/players/full/123.png')
assert.deepEqual(photos.playerScatterHeadshotSources(2,manifest),[])
console.log('Regression numeric, full-sample, null/status, invalidation, legacy parity and headshot source checks passed.')
