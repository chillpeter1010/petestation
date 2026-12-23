import * as THREE from 'three'
import { PARK_BOARD, REPLAY_CAMERAS, type ReplayVenue } from './replayContract'

export function stadiumEffects(root:THREE.Group,boardFrame:THREE.Mesh,interactive=true){
  const portal=new THREE.Group()
  portal.name='stadium-entrance'
  portal.visible=false
  portal.position.set(...REPLAY_CAMERAS.stands.position)
  portal.rotation.x=-Math.atan2(10.2,15.8)
  const wall=new THREE.MeshStandardMaterial({color:0x162836,roughness:.85})
  const light=new THREE.MeshBasicMaterial({color:0xffcc74})
  const trim=new THREE.MeshStandardMaterial({color:0x405668})
  function box(x:number,y:number,z:number,w:number,h:number,d:number,material:THREE.Material){
    const mesh=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),material)
    mesh.position.set(x,y,z)
    portal.add(mesh)
  }
  box(0,2.7,-2,6.2,.2,6,wall)
  box(0,-1.9,-2,6.2,.2,6,wall)
  for(const side of [-1,1]){
    box(side*3,0,-2,.22,5.4,6,wall)
    box(side*2.7,-.85,-2,.09,.09,6,trim)
    box(side*2.85,1.95,-2,.08,.075,6,light)
    for(const z of [-1,-2.9,-4.8]){
      box(side*2.91,0,z,.14,5.25,.12,trim)
      box(side*2.7,-1.35,z,.06,1,.06,trim)
    }
  }
  const board=new THREE.Mesh(new THREE.PlaneGeometry(PARK_BOARD.width,PARK_BOARD.height),new THREE.MeshBasicMaterial({fog:false}))
  board.position.z=PARK_BOARD.thickness/2+.02
  board.name='stadium-schedule'
  const surface=document.createElement('canvas')
  surface.width=1024
  surface.height=512
  const ctx=surface.getContext('2d')
  function paint(name:string){
    if(!ctx)return
    ctx.fillStyle='#08141e'
    ctx.fillRect(0,0,1024,512)
    ctx.fillStyle='#ffc05a'
    ctx.fillRect(44,42,936,10)
    ctx.fillStyle='#153441'
    ctx.fillRect(44,292,936,166)
    ctx.fillStyle='#ffc05a'
    ctx.textAlign='center'
    ctx.font='900 110px system-ui'
    ctx.fillText(name,512,210,932)
    ctx.fillStyle='#c1f5eb'
    ctx.font='700 62px system-ui'
    ctx.fillText(interactive?'MLB    /    SCHEDULE    ↗':'MLB    /    IN GAME',512,395,860)
  }
  if(ctx){
    paint('DaPeter PARK')
    const texture=new THREE.CanvasTexture(surface)
    texture.colorSpace=THREE.SRGBColorSpace
    board.material.map=texture
    board.material.addEventListener('dispose',()=>texture.dispose())
    boardFrame.add(board)
  }else{
    board.geometry.dispose()
    board.material.dispose()
  }
  root.add(portal)
  function scheduleHit(ray:THREE.Raycaster){
    if(!interactive || !ctx)return false
    const uv=ray.intersectObject(board,false)[0]?.uv
    return !!uv && uv.x>=44/1024 && uv.x<=980/1024 && uv.y>=1-458/512 && uv.y<=1-292/512
  }
  return {portal,board:ctx?board:null,scheduleHit,setVenue(v?:ReplayVenue){
    if(!board.material.map)return
    paint(v?.name??'DaPeter PARK')
    board.material.map.needsUpdate=true
  }}
}
