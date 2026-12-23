// CPU-only character asset and roster schema checks. No movement or UI simulation.
import assert from 'node:assert/strict'
import {buildSync} from 'esbuild'
import {fileURLToPath} from 'node:url'
import * as T from 'three'

export async function checkCrew(source) {
  const result=buildSync({
    stdin:{resolveDir:fileURLToPath(new URL('../components/ballpark/runtime/plaza/',import.meta.url)),
      contents:"export * from './parkCrew';export * from './crewPlan';export * from './interiorPlan'"},
    format:'esm',bundle:true,write:false,external:['three']
  })
  const js=result.outputFiles[0].text.replace(/"(three(?:\/[^"]*)?)"/g,(_,id)=>JSON.stringify(import.meta.resolve(id)))
  const {createCrew,readDirectory,eligible,stationsFor,crewFor}=await import('data:text/javascript;base64,'+Buffer.from(js).toString('base64'))
  const group=new T.Group()
  createCrew(group,source,'clubhouse',[],stationsFor('clubhouse',false),{x:0,z:-7})
  assert.equal(group.children.length,3)
  const skins=group.children.map(person=>person.getObjectByProperty('isSkinnedMesh',true))
  assert.equal(new Set(skins.map(m=>m.skeleton)).size,3)
  assert.equal(new Set(skins.map(m=>m.geometry)).size,1)
  assert.equal(new Set(skins.map(m=>m.material)).size,3)
  for(const obj of group.children) {
    const rig=obj.getObjectByProperty('isSkinnedMesh',true).skeleton
    assert.equal(rig.bones.length,65)
    obj.traverse(m=>{
      if(m.isSkinnedMesh)assert.equal(m.skeleton,rig)
      assert.ok(m.matrixWorld.elements.every(Number.isFinite))
    })
  }
  const ankle=person=>person.worldToLocal(person.getObjectByName('foot_l').getWorldPosition(new T.Vector3()))
  assert.ok(ankle(group.children[0]).distanceTo(ankle(group.children[1]))<.005)
  assert.equal(crewFor().length,4)
  assert.deepEqual(crewFor('pitcher-mound').filter(g=>g.role==='pitcher').map(g=>g.slot),[0,1])
  const data={contract_version:'official_active_roster_v1',team_code:'SEA',season:2026,roster_type:'active',
    freshness:'stale',retrieved_at:'2026-12-15',source_as_of:null,
    players:[{player_id:1,name:'A',position_code:'1',jersey_number:'00'},
      {player_id:2,name:'B',position_code:'2',position_name:'Catcher'},
      {player_id:3,name:'C',position_code:'Y'},{player_id:1,name:'duplicate'},{player_id:0,name:'invalid'}]}
  const d=readDirectory(data,'SEA',2026)
  assert.deepEqual(d.members.map(m=>m.id),[1,2,3])
  assert.equal(d.members[0].number,'00')
  assert.equal(d.freshness,'stale')
  assert.deepEqual(d.members.filter(m=>eligible(m,'pitcher')).map(m=>m.id),[1,3])
  assert.deepEqual(d.members.filter(m=>eligible(m,'batter')).map(m=>m.id),[2,3])
  assert.deepEqual(d.members.filter(m=>eligible(m,'catcher')).map(m=>m.id),[2])
  assert.throws(()=>readDirectory(data,'LAD',2026))
  assert.throws(()=>readDirectory(data,'SEA',2025))
  assert.throws(()=>readDirectory({...data,contract_version:'unknown'},'SEA',2026))
  assert.deepEqual(readDirectory({...data,freshness:'unavailable'},'SEA',2026).members,[])
  console.log('Crew asset, seat anchor, independent rigs and roster contracts OK')
}
