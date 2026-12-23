import * as T from 'three'
import type { InteriorKit } from './amenities'
import type { PlazaSolid } from './plazaPhysics'

// Local room coordinates. Each segment owns its jambs, lintel, visual leaves and collision descriptors.
export type Partition = {
  axis:'x'|'z'; at:number; start:number; end:number
  opening?: {center:number; width:number; label:string; name:string; side:1|-1}
}
export const officeWalls: Partition[] = []
for(const s of [-1,1] as const) {
  const span={start:s<0?-12:2.25,end:s<0?-2.25:12}
  officeWalls.push(
    {axis:'z',at:s*2.25,start:-10,end:-1},
    {axis:'x',at:-1,...span,opening:{center:s*6.6,width:2.3,side:1,
      label:s<0?'01   /   MANAGER':'02   /   GENERAL MANAGER',name:s<0?'總教練室':'總管室'}},
    {axis:'x',at:1.8,...span},
    {axis:'x',at:6.45,...span},
    {axis:'z',at:s*2.25,start:1.8,end:6.45,opening:{center:4.12,width:2.06,side:s<0?1:-1,
      label:s<0?'03   /   BRIEFING':'04   /   ANALYTICS',name:s<0?'教練團會議室':'數據分析室'}}
  )
}

export function partitions(group:T.Group, solids:PlazaSolid[], kit:InteriorKit, walls:Partition[],
  height:number, doorMap:T.Texture, sign:(en:string,zh:string,x:number,z:number,angle:number)=>void) {
  const dark='#1a3039', trim='#b98e53'
  const leaf=new T.BoxGeometry()
  const wood=new T.MeshStandardMaterial({map:doorMap,roughness:.62})
  for (const {axis,at,start,end,opening} of walls) {
    const alongX=axis==='x'
    const point=(u:number,v:number):[number,number]=>alongX?[u,at+v]:[at+v,u]
    function piece(draw:InteriorKit['box'],color:string,u:number,y:number,v:number,w:number,h:number,d:number) {
      const [x,z]=point(u,v)
      draw(color,x,y,z,alongX?w:d,h,alongX?d:w)
    }
    function wall(a:number,b:number) {
      const w=b-a,u=(a+b)/2
      piece(kit.fixed,'#dad3bd',u,height/2,0,w,height,.22)
      for(const s of [-1,1]) {
        piece(kit.box,'#33494c',u,.48,s*.123,w,.96,.03)
        piece(kit.box,dark,u,.08,s*.146,w,.16,.036)
        piece(kit.box,trim,u,.98,s*.143,w,.033,.035)
        piece(kit.box,dark,u,height-.105,s*.132,w,.21,.055)
      }
    }
    if (!opening) { wall(start,end);continue }
    const {center,width,side,label,name}=opening
    const h=2.62
    wall(start,center-width/2)
    wall(center+width/2,end)
    piece(kit.fixed,dark,center,(height+h)/2,0,width,height-h,.24)
    piece(kit.box,trim,center,h-.02,0,width+.16,.055,.28)
    piece(kit.lit,'#ffe0a8',center,h-.06,side*.127,width-.15,.024,.04)
    piece(kit.box,trim,center,.008,0,width,.012,.24)
    const [sx,sz]=point(center,side*.136)
    sign(label,name,sx,sz,alongX?(side===1?0:Math.PI):side*Math.PI/2)
    for(const s of [-1,1]) {
      piece(kit.box,dark,center+s*(width/2+.025),h/2,0,.105,h,.29)
      const [x,z]=point(center+s*width/4,0)
      const mesh=new T.Mesh(leaf,wood)
      mesh.scale.set(width/2,h-.06,.084)
      mesh.rotation.y=alongX?0:Math.PI/2
      mesh.position.set(x,h/2,z)
      group.add(mesh)
      const [cx,cz]=point(center,0)
      const travel=s*(width/2+.018)
      solids.push({x:-x,y:h/2,z:-z,w:alongX?width/2:.084,h:h-.06,d:alongX ? .084 : width/2,round:false,
        slide:{cx:-cx,cz:-cz,alongX,dx:alongX?-travel:0,dz:alongX?0:-travel,
          place(px,pz) { mesh.position.set(-px,h/2,-pz) }}})
    }
  }
}
