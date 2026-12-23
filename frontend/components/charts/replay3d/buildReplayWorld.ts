import * as THREE from 'three'
import { canopy, concourse, fascia, feature, landmarks, openDeck, seatBlock } from './parkGeometry'
import { boardPlacement, bowlPoint, wallColumns, deckLift, fenceHeight, MOUND_BASE, MOUND_CENTER_Z, MOUND_PROFILE, PARK_BOARD, PARK_WALL, RUBBER_TOP, FT_TO_METRES as FT, PLATE_FRONT_Y_FT, RUBBER_Y_FT, sampleReplay, worldPoint, type Replay3DInput, type ReplayPoint, type ReplayVenue } from './replayContract'

export function disposeGroup(group:THREE.Object3D) {
  const geometries=new Set<THREE.BufferGeometry>(),materials=new Set<THREE.Material>()
  group.traverse(object=>{
    if (object instanceof THREE.InstancedMesh) object.dispose()
    const drawable=object as THREE.Mesh
    if(drawable.geometry)geometries.add(drawable.geometry)
    if(drawable.material)for(const material of Array.isArray(drawable.material)?drawable.material:[drawable.material])materials.add(material)
  })
  for(const geometry of geometries)geometry.dispose()
  for(const material of materials)material.dispose()
  group.clear()
}

export function buildReplayWorld() {
  const root=new THREE.Group();root.name='historical-world-metres'
  const field=new THREE.Group(),zone=new THREE.Group(),pitches=new THREE.Group(),positionGuide=new THREE.Group()
  field.name='calibration-field';zone.name='statcast-zone';pitches.name='historical-pitches';positionGuide.name='generic-position-guide'
  root.add(field,zone,pitches,positionGuide)
  let texture:THREE.DataTexture|undefined,previous:Replay3DInput|undefined,selectedLocation:THREE.Mesh|undefined
  let actors:{root:THREE.Group;update:(input:Replay3DInput,time?:number)=>void;heldBall?:THREE.Vector3;dispose:()=>void}|undefined
  const mesh=(geometry:THREE.BufferGeometry,color:string|number,position:[number,number,number],name:string,parent=field)=>{
    const item=new THREE.Mesh(geometry,new THREE.MeshStandardMaterial({color,roughness:.94}))
    item.position.set(...position);item.name=name;parent.add(item);return item
  }
  const line=(points:[number,number,number][],color:string|number,opacity=1,parent=field)=>{
    const item=new THREE.Line(new THREE.BufferGeometry().setFromPoints(points.map(p=>new THREE.Vector3(...p))),new THREE.LineBasicMaterial({color,transparent:opacity<1,opacity}))
    parent.add(item);return item
  }
  // A generic ballpark in metres. The bowl is centred beyond second base.
  const {centreZ,radius:wallRadius,height:wallHeight}=PARK_WALL
  const ground = mesh(new THREE.PlaneGeometry(204,204),0x306044,[0,-.015,centreZ],'ground')
  ground.rotation.x = -Math.PI/2
  const turf = new THREE.InstancedMesh(new THREE.PlaneGeometry(148,4),
    new THREE.MeshStandardMaterial({color:0x447c4f,roughness:1}),18)
  turf.name='mowing-stripes'
  const transform=new THREE.Object3D()
  transform.rotation.x=-Math.PI/2
  for(let i=0;i<turf.count;i++){
    transform.position.set(0,-.01,18-i*8)
    transform.updateMatrix()
    turf.setMatrixAt(i,transform.matrix)
  }
  field.add(turf)
  // Cross-sections are revolved in one draw per material, including both decks.
  const fitters:((venue?:ReplayVenue)=>void)[]=[]
  // Every layer uses the same bearings and narrow bevels at wall steps.
  let columns:{c:number;top:number;lift:number}[]=[]
  fitters.push(v=>{
    columns=[]
    if(!v)return
    columns=wallColumns(v).map(c=>({c,top:fenceHeight(v,c),lift:deckLift(v,c)}))
  })
  function profile(name:string, color:number, points:number[][]) {
    const section=points.map(([r,h])=>new THREE.Vector2(r,h))
    function geometry(v?:ReplayVenue){
      const segments=v?columns.length-1:128
      const geo=new THREE.LatheGeometry(section,segments)
      for(let i=0;i<=segments;i++)section.forEach(({x:r,y:h},j)=>{
        const k=i*section.length+j
        geo.attributes.uv!.setX(k,h) // original section height for material trim
        if(!v)return
        const {c,top,lift}=columns[i],p=bowlPoint(v,c,r)
        let y=h+lift
        if(name==='warning-track'||(name==='padded-wall' && !j))y=h
        else if(name==='wall-cap'||name==='padded-wall'||(name==='concourse' && !j))y=top+(h-wallHeight)
        geo.attributes.position!.setXYZ(k,p.x,y,p.z)
      })
      // Remove the corresponding deck wedges rather than burying a pool or
      // a warehouse in the generic grandstand. Keep the track and wall intact.
      if(v && feature(v) && ['concourse','deck-fascia','roof-edge'].includes(name)){
        const index=geo.index!,kept:number[]=[]
        for(let i=0;i<index.count;i+=3){
          const j=Math.floor(Math.min(index.getX(i),index.getX(i+1),index.getX(i+2))/section.length)
          if(!openDeck(v,(columns[j].c+columns[j+1].c)/2))kept.push(index.getX(i),index.getX(i+1),index.getX(i+2))
        }
        geo.setIndex(kept)
      }
      if(v)geo.computeVertexNormals()
      return geo
    }
    const surface=mesh(geometry(),color,[0,0,centreZ],name)
    surface.material.side=THREE.DoubleSide
    fitters.push(v=>{
      surface.geometry.dispose()
      surface.geometry=geometry(v)
    })
  }
  profile('warning-track',0x936249,[[66,-.004],[71,-.004]])
  profile('padded-wall',0x123d40,[[wallRadius,0],[wallRadius,wallHeight],[wallRadius+.4,wallHeight]])
  profile('wall-cap',0xefa94a,[[70.97,3.32],[70.97,3.48],[71.45,3.48]])
  profile('concourse',0x183245,concourse)
  profile('deck-fascia',0x2c7890,fascia)
  profile('roof-edge',0x9eafba,canopy)
  const sections=64, venueSections=180, rows=18
  const seats=new THREE.InstancedMesh(new THREE.BoxGeometry(),new THREE.MeshStandardMaterial({roughness:.93}),venueSections*rows)
  seats.name='stepped-seating'
  const seatColour=new THREE.Color()
  for(let row=0;row<rows;row++){
    const upper=row>=9, r=(upper?78.6:72.4)+(row%9)*.88
    const y=(upper?10.95:3.85)+(row%9)*(upper ? .59:.46)
    for(let j=0;j<sections;j++){
      const angle=2*Math.PI*j/sections, index=row*sections+j
      transform.rotation.set(0,angle,0)
      transform.position.set(Math.sin(angle)*r,y,centreZ+Math.cos(angle)*r)
      transform.scale.set(2*r*Math.tan(Math.PI/sections)-.78,.45,.92)
      transform.updateMatrix()
      seats.setMatrixAt(index,transform.matrix)
      seatColour.setHex(j%8<4?0x305874:0x276369).multiplyScalar((upper ? .76:1)*(.85+(row%3)*.1))
      seats.setColorAt(index,seatColour)
    }
  }
  for(let i=sections*rows;i<seats.count;i++){
    seats.getColorAt(i%(sections*rows),seatColour)
    seats.setColorAt(i,seatColour)
  }
  seats.count=sections*rows
  field.add(seats)
  const {width,height,trim,thickness}=PARK_BOARD
  const boardFrame=mesh(new THREE.BoxGeometry(width+2*trim,height+2*trim,thickness),0x102526,[0,0,0],'batters-eye')
  const posts=[-1,1].map(side=>mesh(new THREE.BoxGeometry(.48,1,.46),0x233843,[side*width*.32,0,0],'board-post'))
  function fitBoard(v?:ReplayVenue){
    const {y,z}=boardPlacement(v)
    boardFrame.position.set(0,y,z)
    const bottom=y-height/2-trim
    for(const post of posts){
      post.scale.y=bottom
      post.position.setY(bottom/2).setZ(z)
    }
  }
  fitBoard()
  fitters.push(fitBoard)
  const originalSeats=seats.instanceMatrix.array.slice(0,seats.count*16)
  fitters.push(v=>{
    seats.count=0
    if(!v){seats.instanceMatrix.array.set(originalSeats);seats.count=sections*rows}
    else {
      const lifts=Array.from({length:venueSections},(_,j)=>deckLift(v,358-j*4))
      for(let row=0;row<rows;row++)for(let j=0;j<venueSections;j++){
        const block=seatBlock(v,j,row,lifts[j])
        if(!block)continue
        transform.rotation.set(0,block.yaw,0)
        transform.position.set(...block.center)
        transform.scale.set(...block.size)
        transform.updateMatrix()
        seats.setMatrixAt(seats.count++,transform.matrix)
      }
    }
    seats.instanceMatrix.needsUpdate=true
    seats.computeBoundingSphere()
  })
  const scenery=new THREE.Group()
  scenery.name='park-landmarks'
  field.add(scenery)
  let detailLevel=true
  function setDetail(enabled:boolean){
    detailLevel=enabled
    for(const batch of scenery.children)batch.visible=enabled || !batch.userData.detail
  }
  fitters.push(v=>{
    disposeGroup(scenery)
    const parts=landmarks(v)
    for(const detail of [false,true]){
      const pieces=parts.filter(p=>!!p.detail===detail)
      if(!pieces.length)continue
      const batch=new THREE.InstancedMesh(new THREE.BoxGeometry(),new THREE.MeshStandardMaterial({roughness:.78}),pieces.length)
      batch.name=feature(v)+(detail?'-detail':'-structure')
      batch.userData.detail=detail
      pieces.forEach((p,i)=>{
        transform.position.set(...p.center)
        transform.rotation.set(0,p.yaw,0)
        transform.scale.set(...p.size)
        transform.updateMatrix()
        batch.setMatrixAt(i,transform.matrix)
        batch.setColorAt(i,seatColour.setHex(p.color))
      })
      scenery.add(batch)
    }
    setDetail(detailLevel)
  })
  const ripple=new THREE.Mesh(new THREE.RingGeometry(.81,1,32),new THREE.MeshBasicMaterial({color:0xe5ffff,transparent:true,depthWrite:false,side:THREE.DoubleSide}))
  ripple.name='pool-ripple'
  ripple.rotation.x=-Math.PI/2
  ripple.visible=false
  field.add(ripple)
  const baseOffset=90*FT/Math.SQRT2
  const foulOffset=(-centreZ+Math.sqrt(2*wallRadius**2-centreZ**2))/2
  for(const side of [-1,1]){
    const chalk=line([[0,.018,0],[side*foulOffset,.018,-foulOffset]],0xf8f1d9,.86)
    const pole=mesh(new THREE.CylinderGeometry(.085,.11,15,8),0xffc339,[side*foulOffset,7.5,-foulOffset],'foul-pole')
    fitters.push(v=>{
      const d=v?v.radii[side<0?0:360]/Math.SQRT2:foulOffset
      const h=Math.max(15,fenceHeight(v,side*180)+4)
      pole.visible=side>0 || feature(v)!=='warehouse'
      pole.scale.y=h/15
      pole.position.set(side*d,h/2,-d)
      chalk.scale.set(d/foulOffset,1,d/foulOffset)
    })
    const lane=mesh(new THREE.PlaneGeometry(90*FT,6*FT),0xb06c47,[side*baseOffset/2,-.002,-baseOffset/2],'base-path')
    lane.rotation.set(-Math.PI/2,side*Math.PI/4,0,'YXZ')
  }
  // One continuous skinned infield. The outfield edge is a circular arc
  // about the mound, the grass edge rounds the three corners of the diamond.
  const dirt=new THREE.Shape()
  const arcRadius=95*FT, centre=-MOUND_CENTER_Z
  const edge=(centre+Math.sqrt(2*arcRadius**2-centre**2))/2
  const angle=Math.atan2(edge-centre,edge)
  dirt.absarc(0,centre,arcRadius,angle,Math.PI-angle,false)
  dirt.lineTo(-baseOffset-1.5,baseOffset-1.5)
  dirt.quadraticCurveTo(-baseOffset,baseOffset-3.1,-baseOffset+3,baseOffset-4.4)
  dirt.quadraticCurveTo(-baseOffset+4,baseOffset-3.4,-baseOffset+4,baseOffset)
  dirt.lineTo(-2,2*baseOffset-6)
  dirt.quadraticCurveTo(0,2*baseOffset-4,2,2*baseOffset-6)
  dirt.lineTo(baseOffset-4,baseOffset)
  dirt.quadraticCurveTo(baseOffset-4,baseOffset-3.4,baseOffset-3,baseOffset-4.4)
  dirt.quadraticCurveTo(baseOffset,baseOffset-3.1,baseOffset+1.5,baseOffset-1.5)
  dirt.closePath()
  mesh(new THREE.ShapeGeometry(dirt,48),0xb06c47,[0,0,0],'infield-dirt').rotation.x=-Math.PI/2
  for(const side of [-1,0,1]){
    const x=side*baseOffset,z=side ? -baseOffset : -2*baseOffset
    mesh(new THREE.BoxGeometry(.457,.09,.457),0xf4e9ce,[x,.048,z],'base').rotation.y=Math.PI/4
  }
  mesh(new THREE.CircleGeometry(11*FT,64),0xb06c47,[0,0,0],'dirt').rotation.x=-Math.PI/2
  const moundProfile=MOUND_PROFILE.map(([r,y])=>new THREE.Vector2(r,y))
  mesh(new THREE.LatheGeometry(moundProfile,64),0x996742,[0,MOUND_BASE,MOUND_CENTER_Z],'mound')
  mesh(new THREE.BoxGeometry(2*FT,.025,.5*FT),0xeeeadd,[0,RUBBER_TOP-.0125,-RUBBER_Y_FT*FT],'pitching-rubber')
  const plateShape=new THREE.Shape()
  for(const [i,[x,y]] of [[0,0],[17/24,17/24],[17/24,17/12],[-17/24,17/12],[-17/24,17/24]].entries()){
    if(!i)plateShape.moveTo(x*FT,y*FT);else plateShape.lineTo(x*FT,y*FT)
  }
  plateShape.closePath()
  const plate=mesh(new THREE.ShapeGeometry(plateShape),0xf6f0df,[0,.012,0],'home-plate');plate.rotation.x=-Math.PI/2
  // Two ground-plane boxes: 4 x 6 ft, centred along the plate; never shifted in screen pixels.
  for(const side of [-1,1]){
    const inner=17/24+.5,outer=inner+4,centerY=17/24
    const corners=[[side*inner,centerY-3],[side*outer,centerY-3],[side*outer,centerY+3],[side*inner,centerY+3],[side*inner,centerY-3]]
    line(corners.map(([x,y])=>[x*FT,.02,-y*FT]),0xf8f1d9).name=`batter-box-${side}`
  }
  const ball=mesh(new THREE.SphereGeometry(.037,14,10),0xffffff,[0,0,0],'ball',root)
  const release=mesh(new THREE.SphereGeometry(.075,14,10),0xffc454,[0,0,0],'measured-release',root)
  // Ground reference and estimated arc have separate lifetimes. In particular
  // the official point can exist even without launch speed or launch angle.
  const spray=new THREE.Mesh(new THREE.RingGeometry(.81,1,48),new THREE.MeshBasicMaterial({
    color:0x54eaff,side:THREE.DoubleSide,transparent:true,depthTest:false,depthWrite:false,fog:false
  }))
  spray.rotation.x=-Math.PI/2
  spray.name='official-spray-reference'
  spray.renderOrder=10
  // Rebuild only a short, fixed-size history from absolute pitch time.
  // RGBA vertex colours fade by age, including when paused or scrubbing.
  const tailSeconds=.30
  const slots=Math.ceil(tailSeconds*120)+2
  const positions=new THREE.BufferAttribute(new Float32Array(slots*3),3)
  const colours=new THREE.BufferAttribute(new Float32Array(slots*4),4)
  const trail=new THREE.Line(new THREE.BufferGeometry(),new THREE.LineBasicMaterial({
    vertexColors:true,transparent:true,depthWrite:false,fog:false
  }))
  trail.geometry.setAttribute('position',positions)
  trail.geometry.setAttribute('color',colours)
  trail.frustumCulled=false
  trail.name='estimated-airborne-path'
  root.add(spray,trail)
  const releaseStem=line([[0,0,0],[0,0,0]],0xffc454,.6,root);releaseStem.name='release-ground-reference'
  const scoutRing=new THREE.Mesh(new THREE.RingGeometry(.92,1,64),new THREE.MeshBasicMaterial({color:0xffd34d,side:THREE.DoubleSide,depthTest:false,depthWrite:false}))
  scoutRing.name='historical-swing-concentration-not-observed-intent';scoutRing.renderOrder=8;scoutRing.visible=false;root.add(scoutRing)
  const guide=mesh(new THREE.TorusGeometry(.22,.018,6,28),0x81ddf2,[0,.03,0],'batter-feet-guide',positionGuide);guide.rotation.x=-Math.PI/2
  const guideStem=line([[0,0,0],[0,1.65,0]],0x81ddf2,.5,positionGuide)
  guideStem.name='generic-height-guide-not-player-model'
  const candidates:THREE.Object3D[]=[]
  const previewStage=new THREE.Group();previewStage.name='video-pose-stage';root.add(previewStage)
  const stage=mesh(new THREE.PlaneGeometry(9,8),0x31464b,[0,.254,-RUBBER_Y_FT*FT],'reference-stage',previewStage);stage.rotation.x=-Math.PI/2
  const grid=new THREE.GridHelper(8,16,0x82aaa7,0x496568);grid.position.set(0,.255,-RUBBER_Y_FT*FT);previewStage.add(grid);previewStage.visible=false

  function update(input:Replay3DInput) {
    if(previous?.venue!==input.venue)for(const fit of fitters)fit(input.venue)
    scoutRing.visible=Boolean(input.scoutTarget)&&!input.previewOnly
    if(input.scoutTarget){
      const {u,v}=input.scoutTarget
      scoutRing.position.set((-17/24+u*17/12)*FT,(input.zoneBottom+v*(input.zoneTop-input.zoneBottom))*FT,-PLATE_FRONT_Y_FT*FT+.008)
      scoutRing.scale.setScalar((.55-.36*Math.max(0,Math.min(1,input.progress)))*FT)
    }
    field.visible=!input.previewOnly;zone.visible=!input.previewOnly;pitches.visible=!input.previewOnly&&!input.batterSwingReference;previewStage.visible=Boolean(input.previewOnly)
    if(previous?.zoneTop!==input.zoneTop||previous?.zoneBottom!==input.zoneBottom||previous?.heatmap!==input.heatmap){
      disposeGroup(zone);texture?.dispose();texture=undefined
      const z=-PLATE_FRONT_Y_FT*FT,half=17/24*FT,bottom=input.zoneBottom*FT,top=input.zoneTop*FT
      const outline=(x0:number,y0:number,x1:number,y1:number,color:number)=>line([[x0,y0,z],[x1,y0,z],[x1,y1,z],[x0,y1,z],[x0,y0,z]],color,1,zone)
      outline(-half,bottom,half,top,0xffffff).name='true-zone-17-inch'
      outline(-half-.18*FT,bottom-.18*FT,half+.18*FT,top+.18*FT,0x75f3cd).name='margin-guide-only'
      if(input.heatmap.length){
        const size=256,pad=Math.max(.3,...input.heatmap.flatMap(b=>[-b.bounds[0],-b.bounds[1],b.bounds[2]-1,b.bounds[3]-1])),span=1+2*pad,bytes=new Uint8Array(size*size*4)
        for(const band of input.heatmap){
          const [x0,y0,x1,y1]=band.bounds,color=new THREE.Color(band.color).convertLinearToSRGB()
          for(let y=Math.max(0,Math.floor((y0+pad)/span*size));y<Math.min(size,Math.ceil((y1+pad)/span*size));y++){
            for(let x=Math.max(0,Math.floor((x0+pad)/span*size));x<Math.min(size,Math.ceil((x1+pad)/span*size));x++){
              const offset=(y*size+x)*4;bytes.set([Math.round(color.r*255),Math.round(color.g*255),Math.round(color.b*255),Math.round(band.opacity*255)],offset)
            }
          }
        }
        texture=new THREE.DataTexture(bytes,size,size);texture.colorSpace=THREE.SRGBColorSpace;texture.needsUpdate=true
        texture.magFilter=THREE.LinearFilter;texture.minFilter=THREE.LinearFilter
        const overlay=new THREE.Mesh(new THREE.PlaneGeometry(2*half*span,(top-bottom)*span),new THREE.MeshBasicMaterial({map:texture,transparent:true,side:THREE.DoubleSide,depthWrite:false}))
        overlay.position.set(0,(top+bottom)/2,z);zone.add(overlay)
      }
    }
    if(previous?.points!==input.points||previous?.paths!==input.paths||previous?.color!==input.color||previous?.selectedKey!==input.selectedKey){
      disposeGroup(pitches);candidates.length=0
      for(const path of input.paths){
        if(path.key===input.selectedKey)continue
        const item=line(path.points.map(worldPoint),path.color,.3,pitches)
        item.userData.pitchKey=path.key;candidates.push(item)
        const end=path.points.at(-1)
        if(end){const dot=mesh(new THREE.SphereGeometry(.035,8,6),path.color,worldPoint(end),'pitch-location',pitches);dot.userData.pitchKey=path.key;candidates.push(dot)}
      }
      const selectedLine=line(input.points.map(worldPoint),input.color,1,pitches);selectedLine.name='selected-source-path'
      selectedLine.userData.pitchKey=input.selectedKey;candidates.push(selectedLine)
      const end=input.points.at(-1)
      selectedLocation=end?mesh(new THREE.SphereGeometry(.039,16,12),input.color,worldPoint(end),'selected-pitch-location',pitches):undefined
      if(selectedLocation){
        selectedLocation.userData.pitchKey=input.selectedKey
        selectedLocation.visible=false
      }
      if(input.points[0]){
        const start=worldPoint(input.points[0]);release.position.set(...start)
        releaseStem.geometry.dispose();releaseStem.geometry=new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(start[0],.02,start[2]),new THREE.Vector3(...start)])
      }
    }
    // The ball may move on to the catcher or the field. Keep a separate
    // marker at the plate, and never raycast it before arrival or on rewind.
    if(selectedLocation){
      const arrived=pitches.visible && input.progress>=1-1e-8
      if(arrived!==selectedLocation.visible){
        selectedLocation.visible=arrived
        if(arrived)candidates.push(selectedLocation)
        else candidates.splice(candidates.indexOf(selectedLocation),1)
      }
    }
    const current=sampleReplay(input.points,input.progress)
    ball.userData.pitchKey=input.selectedKey
    ball.visible=!input.batterSwingReference&&Boolean(current)&&(!input.motion||input.motion.timeSeconds>=0)
    // Keep the measured marker out of the hand while inspecting a delivery.
    release.visible=!input.batterSwingReference&&Boolean(input.points.length)&&(!input.motion||!!input.deliveryGuide)
    release.scale.setScalar(input.motion ? .28 : 1)
    releaseStem.visible=release.visible
    spray.visible=!!input.spray && (!!input.overview || input.progress>=1-1e-8)
    spray.material.color.setHex(input.hit?.path.end==='catch'?0xffca68:0x54eaff)
    const hit=input.hit
    if(input.spray){
      const fielding=hit?.path.end==='ground' && input.action?.plan.jobs.find(j=>j.ground)
      const mark=fielding?fielding.goal:hit?.path.end==='catch'?hit.path.nodes.at(-1)!.xyz:input.spray
      spray.position.set(mark[0],.055,mark[2])
      const arrival=fielding?fielding.arrive:hit?.path.duration
      const now=hit?hit.elapsed+hit.hold:0
      const approach=arrival?THREE.MathUtils.smoothstep(now,0,arrival):0
      spray.scale.setScalar(.92-.64*approach)
    }
    trail.visible=false
    ball.scale.setScalar(1)
    if(hit){
      const now=hit.elapsed+hit.hold
      let count=0
      const append=(t:number,xyz:[number,number,number])=>{
        const alpha=1-(now-t)/tailSeconds
        if(alpha<=0 || count>=slots)return
        positions.setXYZ(count,...xyz)
        colours.setXYZW(count++,1,.62,.055,alpha*alpha)
      }
      for(let i=Math.max(0,hit.index-slots+2);i<=hit.index;i++){
        const node=hit.path.nodes[i]
        if(node.t<(input.action?.plan.keys[0]?.t??Infinity))append(node.t,node.xyz)
      }
      if(input.action?.ball){
        const keys=input.action.plan.keys
        const release=input.action.plan.jobs.filter(j=>j.throwTo && j.until<=now).at(-1)?.until
        for(const k of keys){
          if(k.t>=now)break
          if(k.t>=now-tailSeconds && (release==null || (k.t>=release && k.label==='傳球')))append(k.t,k.xyz)
        }
        append(now,input.action.ball)
      }else if(hit.elapsed>hit.path.nodes[hit.index].t)append(hit.elapsed,hit.xyz)
      trail.geometry.setDrawRange(0,count)
      positions.needsUpdate=colours.needsUpdate=true
      trail.visible=count>1 && !input.action?.holder
      ball.position.set(...hit.xyz)
    }else if(current)ball.position.set(...worldPoint(current))
    const action=input.action
    const landing=action?.plan.landing
    const age=landing && action?action.t-landing.t:-1
    ripple.visible=landing?.label==='落入泳池' && age>=0 && age<.7
    if(landing && ripple.visible){
      ripple.position.set(...landing.xyz)
      ripple.scale.setScalar(.08+.7*age)
      ripple.material.opacity=1-age/.7
    }
    if(action?.ball){
      if(landing && age>=(landing.label==='落入泳池'?0:.22))ball.visible=false
      ball.position.set(...action.ball)
      // Once secured the ball is inside the glove, not suspended over a bag.
      if(input.defense && (action.plan.call || action.plan.jobs.length) &&
        action.t>(action.plan.keys.at(-1)?.t??Infinity)+.12)ball.visible=false
    }
    positionGuide.visible=!input.previewOnly&&(!actors||input.showActors===false)&&(input.stand==='R'||input.stand==='L')
    positionGuide.position.set((input.stand==='R'?-1:1)*3.2*FT,0,-17/24*FT)
    const height=input.batterHeightM
    guideStem.scale.y=typeof height==='number'&&Number.isFinite(height)&&height>0 ? height/1.65 : 1
    previous=input
    actors?.update(input)
    if(action?.holder && actors?.heldBall)ball.position.copy(root.worldToLocal(actors.heldBall.clone()))
  }
  return {root,field,boardFrame,setDetail,zone,pitches,ball,release,candidates,update,
    attachActors(value:NonNullable<typeof actors>){actors=value;root.add(value.root);if(previous)update(previous)},
    previewActors(time:number){if(previous?.actorPose==='idle')actors?.update(previous,time)},
    get idlePreview(){return Boolean(actors&&previous?.actorPose==='idle'&&previous.showActors!==false)},
    dispose(){actors?.root.removeFromParent();actors?.dispose();actors=undefined;texture?.dispose();disposeGroup(root)},
  }
}
