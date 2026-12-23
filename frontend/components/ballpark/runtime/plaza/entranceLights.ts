import * as T from 'three'
import { entrances, ringRadius } from './plazaSession'

// One shared floor decal. Coordinates and trigger radius come from the same entrance records.
export function createEntranceLights() {
  const group = new T.Group()
  const plane = new T.PlaneGeometry(ringRadius * 2.32, ringRadius * 2.32)
  const material = new T.ShaderMaterial({
    transparent: true, depthWrite: false, toneMapped: false,
    uniforms: { glow: { value: 1 } },
    vertexShader: `
      varying vec2 point;
      void main() {
        point = (uv - .5) * 2.32;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
      }`,
    fragmentShader: `
      varying vec2 point;
      uniform float glow;
      void main() {
        float r = length(point);
        float d = abs(r - .945);
        float aa = max(fwidth(r), .003);
        float rim = 1. - smoothstep(.022, .022 + aa, d);
        float inner = 1. - smoothstep(.009, .009 + aa, abs(r - .79));
        float accents = smoothstep(.965, .995, abs(cos(2. * atan(point.y, point.x + .00001))));
        float halo = exp(-8. * d) * glow;
        float opacity = .11 * (1. - smoothstep(.55, .94, r)) + .46 * halo + .83 * rim
                      + inner * (.38 + .52 * accents);
        vec3 gold = mix(vec3(1., .36, .035), vec3(1., .93, .67), rim * .82 + .18 * accents);
        gl_FragColor = vec4(gold, min(1., opacity) * (1. - smoothstep(1., 1.15, r)));
        #include <colorspace_fragment>
      }`
  })
  for (const door of entrances) {
    const light = new T.Mesh(plane, material)
    light.rotation.x = -Math.PI / 2
    light.position.fromArray(door.center)
    light.position.y += .012
    group.add(light)
  }
  return { group, update(time: number) { material.uniforms.glow.value = 1 + .21 * Math.sin(time * .0024) } }
}
