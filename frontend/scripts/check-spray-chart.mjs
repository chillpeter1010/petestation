// Pure geometry/filter/source checks, no browser or visual acceptance.
import fs from 'node:fs'
import assert from 'node:assert/strict'
import ts from 'typescript'
const source=fs.readFileSync(new URL('../utils/sprayChart.ts',import.meta.url),'utf8')
const js=ts.transpileModule(source,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ES2022}}).outputText
const lib=await import(`data:text/javascript;base64,${Buffer.from(js).toString('base64')}`)
const bases=lib.sprayBases(),distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y)
const home={x:0,y:0}
assert.ok(Math.abs(distance(home,bases[0])-90)<1e-9)
assert.ok(Math.abs(distance(bases[0],bases[1])-90)<1e-9)
assert.ok(Math.abs(distance(bases[1],bases[2])-90)<1e-9)
assert.ok(Math.abs(distance(bases[2],home)-90)<1e-9)
assert.deepEqual(lib.toSpraySvg(-47.7,167.1),{x:-47.7,y:-167.1})
const rows=[
  {selected_key:'home',venue_id:31,home_team:'PIT',events:'single',x_ft:0,y_ft:0,p_throws:'R',stand:'R',batted_direction:'Pull',bb_type:'line_drive'},
  {selected_key:'away',venue_id:15,home_team:'PIT',events:'home_run',x_ft:100,y_ft:330,p_throws:'L',stand:'R',batted_direction:'Oppo',bb_type:'fly_ball'},
  {selected_key:'missing',venue_id:31,events:'field_out',x_ft:null,y_ft:null,p_throws:'R',stand:'L',batted_direction:null,bb_type:'ground_ball'}
]
const filters={mode:'pnc',hitsOnly:false,hand:'All',stand:'All',direction:'All',type:'All'}
const homeRows=lib.filterSprayEvents(rows,filters)
assert.equal(homeRows.length,2);assert.equal(homeRows.filter(lib.hasSprayPoint).length,1)
assert.ok(!homeRows.some(r=>r.selected_key==='away'),'PNC selection must use venue identity, not home team')
assert.equal(lib.filterSprayEvents(rows,{...filters,hitsOnly:true}).length,1)
assert.equal(lib.filterSprayEvents(rows,{...filters,mode:'generic',direction:'Oppo',type:'AIR'})[0].selected_key,'away')
assert.deepEqual(lib.filterSprayEvents(rows,{...filters,mode:'venue',venueId:15}).map(r=>r.selected_key),['away'])
assert.deepEqual(lib.filterSprayEvents(rows,{...filters,mode:'venue',venueId:999}),[])
assert.equal(lib.hasSprayPoint(rows[0]),true);assert.equal(lib.hasSprayPoint(rows[2]),false)
assert.equal(lib.sprayViewBox(1,0,0),'-340 -470 680 560')
assert.equal(lib.sprayViewBox(2,0,0),'-170 -330 340 280')
const chart=fs.readFileSync(new URL('../components/charts/BattedBallSprayChart.vue',import.meta.url),'utf8')
assert.equal((chart.match(/<svg /g)||[]).length,1)
assert.ok(chart.includes('sprayViewBox(zoom,panX,panY)'))
assert.ok(!chart.includes('hit_distance_sc'),'Projected HR distance cannot position a spray point')
const panel=fs.readFileSync(new URL('../components/batter/BatterSprayPanel.vue',import.meta.url),'utf8')
assert.ok(panel.includes('PitchVideoDialog'));assert.ok(panel.includes('controller?.abort()'));assert.ok(panel.includes('id!==generation'))
console.log('Spray source PASS: 90ft bases, shared coordinate frame, actual venue filter, missing/zero points, zoom and shared video ownership. UI acceptance pending.')
