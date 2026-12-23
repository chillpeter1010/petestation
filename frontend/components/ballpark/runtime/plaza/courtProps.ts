import * as T from 'three'
import type { createPersonRig } from './personRig'

export function courtProps(group:T.Group) {
  const bottle=new T.Group(), stick=new T.Group()
  group.add(bottle,stick)
  function tube(parent:T.Group,r:number,h:number,y:number,color:string) {
    const mesh=new T.Mesh(new T.CylinderGeometry(r,r,h,12),new T.MeshStandardMaterial({color}))
    mesh.position.y=y
    parent.add(mesh)
  }
  tube(bottle,.037,.17,0,'#7baab9')
  tube(bottle,.038,.068,-.01,'#f6ebd6')
  tube(bottle,.02,.035,.102,'#3b706b')
  tube(stick,.004,.079,0,'#efe7cf')
  tube(stick,.0042,.021,.042,'#b28861')
  tube(stick,.0043,.006,-.042,'#e26b38')
  const wisps=Array.from({length:5},()=>{
    const mesh=new T.Mesh(new T.SphereGeometry(1,6,5),
      new T.MeshBasicMaterial({color:'#d4dddf',transparent:true,depthWrite:false}))
    group.add(mesh)
    return mesh
  })
  const palm=new T.Vector3()
  function clear() {
    bottle.visible=stick.visible=false
    for(const cloud of wisps) cloud.visible=false
  }
  clear()
  function place(rig:ReturnType<typeof createPersonRig>,hand:'l'|'r',water:boolean,lift:number,
    elapsed:number,putOut:number,reduced:boolean) {
    clear()
    rig.gripPoint(hand,palm)
    group.worldToLocal(palm)
    const prop=water?bottle:stick
    prop.visible=true
    prop.position.copy(palm)
    // Player faces -Z at both stations. Lower the tip to the receptacle on extinguish.
    prop.rotation.x=water ? 1.2*lift : 1.46-.98*putOut
    if(water || reduced || putOut>0 || elapsed<1) return
    for(const [i,cloud] of wisps.entries()) {
      const age=(elapsed*1.4+i/wisps.length)%1
      cloud.visible=true
      cloud.material.opacity=.19*(1-age)
      cloud.scale.setScalar(.009+age*.033)
      cloud.position.copy(palm)
      cloud.position.x+=.033*Math.sin(age*5)
      cloud.position.y+=age*.31
      cloud.position.z-=.05
    }
  }
  return {clear,place}
}
