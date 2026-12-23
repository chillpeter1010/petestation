import type { sites } from './campusPlan'

// All façades use metres relative to their own door. +v faces the visitor.
type Site = typeof sites[number]
export type FacadePart = (tint: string, u: number, y: number, v: number,
  w: number, h: number, d: number, fixed?: boolean, yaw?: number, pitch?: number) => void

const steel = '#193139', stone = '#ead9b9', brass = '#d79241', glass = '#34596a'
const sides = [-1, 1]

export function stadium(box: FacadePart, lamp: FacadePart) {
  // A glass concourse above a masonry arcade, with a projecting ticket canopy.
  box('#944c39', 0, 2.35, -.01, 23.96, 4.7, .08)
  box(steel, 0, 4.5, .38, 24.3, .36, 1.16)
  box(stone, 0, 4.76, .41, 24.4, .16, 1.25)
  box(steel, 0, 6.24, .08, 12, 2.46, .31)
  box(brass, 0, 7.42, .27, 12.2, .1, .1)
  for (let i = -8; i <= 8; i++) {
    box(i % 2 ? '#42687a' : glass, i * 1.4, 8.47, .09, 1.34, 1.64, .17)
    box(steel, i * 1.4, 8.2, .21, 1.39, .055, .045)
  }
  for (const side of sides) {
    for (const bay of [3.1, 6.15, 9.2, 11.6]) {
      box(stone, side * bay, 2.2, .24, .52, 4.4, .56, true)
      box(steel, side * bay, .45, .31, .65, .9, .62, true)
      box(stone, side * bay, 4.13, .31, .82, .24, .73)
    }
    for (const bay of [4.62, 7.67, 10.4]) {
      const wide = bay > 10 ? 1.77 : 2.4
      box(steel, side * bay, 2, .1, wide, 3.82, .11)
      box(glass, side * bay, 2.26, .18, wide - .15, 2.28, .09)
      box(stone, side * bay, 1.07, .24, wide, .12, .36, true)
      box(steel, side * bay, 2.4, .25, .065, 2.22, .06)
      lamp('#ffe1a1', side * bay, 3.68, .19, wide - .24, .12, .08)
    }
    box(steel, side * 9, 6.1, .15, 5.5, 2.33, .27)
    for (let i = 0; i < 7; i++) box('#476373', side * (6.72 + i * .76), 6.1, .32, .08, 2.26, .14)
    box(stone, side * 2.53, 1.64, .16, .34, 3.25, .35, true)
    box(glass, side * 1.98, 1.45, .22, .5, 2.79, .09)
    for (let i = 0; i < 5; i++) {
      box(steel, side * (i * .66 + .34), 3.23, 1.55, .063, .16, 2.9, false, 0, -.07)
    }
  }
  box('#315060', 0, 3.41, 1.55, 7.26, .13, 3.06, true)
  lamp('#ffdfa2', 0, 3.34, 3.08, 7.3, .14, .095)
  // Successive round galleries on radial bays. Leave the sightline to the main sign open.
  for (let i = -4; i <= 4; i++) {
    const angle = i * .155
    const sin = Math.sin(angle), cos = Math.cos(angle)
    const radius = 20
    const u = sin * radius, v = cos * radius - 22.6
    box(steel, u, 11.14, v, 3.15, 2.85, 4.86, false, angle)
    for (let level = 0; level < 2; level++) {
      const y = 10.54 + level * 1.43
      const depth = 2.55 + level * .31
      box(level ? '#32615e' : '#2b4957', u + sin * depth, y, v + cos * depth, 3.55, 1.18, .63, false, angle)
      box(stone, u + sin * (depth + .04), y + .58, v + cos * (depth + .04), 3.57, .12, .85, false, angle)
      lamp('#ffbb54', u + sin * (depth + .36), y - .37, v + cos * (depth + .36), 3.46, .075, .06, false, angle)
    }
    box(steel, u + sin * 1.32, 13.38, v + cos * 1.32, .22, 2.26, .25, false, angle)
    box('#b8cabf', u, 14.45, v, 3.98, .18, 8.2, false, angle, -.135)
    box(steel, u + sin * 4, 15, v + cos * 4, 3.86, .26, .24, false, angle)
  }
  // Floodlight pylons, service ladders and three banks of individual luminaires.
  for (const side of sides) {
    const x = side * 10.15
    for (const dx of [-.44, .44]) box(steel, x + dx, 14, -1.42, .18, 9, .22)
    for (let i = 0; i < 14; i++) box(steel, x, 10 + i * .57, -1.42, 1, .09, .12)
    box(steel, x, 18.6, -1.34, 4.45, 2.23, .44, false, 0, .24)
    for (let col = -3; col <= 3; col++) for (let row = -1; row <= 1; row++) {
      lamp('#fff4d2', x + col * .61, 18.52 + row * .65, -1.04 + row * .16,
        .51, .52, .14, false, 0, .24)
    }
  }
}

export function facility(site: Site, box: FacadePart, lamp: FacadePart) {
  const { id, color, height, width } = site
  const office = id === 'team-office', arcade = id === 'video'
  const cages = id === 'batting' || id === 'pitching'
  const wall = office ? '#98503d' : arcade ? '#31263e' : cages ? '#53645e' : '#c5d2cc'
  box(wall, 0, height / 2, 0, width, height, .06)
  box(steel, 0, .26, .04, width, .52, .1)
  lamp('#ffde9d', 0, 3, 1.78, 5.9, .05, .14)
  for (const s of sides) {
    const span = width / 2 - 2.8
    const x = s * (2.55 + span / 2)
    box(color, s * 2.46, 1.55, .15, .23, 3.1, .38, true)
    box(steel, x, 1.9, .075, span, 2.79, .15)
    box(glass, x, 1.92, .16, span - .19, 2.53, .08)
    box(stone, x, .66, .2, span, .12, .31, true)
    if (cages) {
      // Horizontal vents and exposed rafters distinguish the two practice halls.
      for (let j = 0; j < 9; j++) box(color, x, .85 + j * .29, .26, span, .1, .14)
      for (const offset of [-1, 1]) box(steel, x + offset * span * .31, 1.98, .34, .075, 2.68, .12)
      box(color, x, 4.1, .05, span, 1.36, .24)
      for (const v of [-.6, -3.4, -6.38]) {
        box(steel, s * 1.84, height + .42, v, .17, 1.02, .18)
        box(stone, s * 1.84, height + .95, v, 3.85, .15, .28)
      }
      box(color, s * 1.84, height + 1.06, -3.47, 3.85, .11, 6.48)
    } else if (arcade) {
      for (let i = 0; i < 6; i++) {
        lamp(i % 2 ? '#fe8954' : '#8ad0de', x + s * (i - 2.5) * .57, 1.89, .29,
          .19, .46 + (i * 7 % 5) * .43, .12)
      }
      for (let i = 0; i < 14; i++) lamp('#ffcd6c', s * (.22 + i * .51), 4.48, .18, .14, .14, .08)
      box('#8a4067', s * 6.7, 2.33, .33, .38, 4.62, .7, true)
    } else {
      for (let i = 0; i <= 5; i++) {
        const u = x + (i / 5 - .5) * span
        box(office ? stone : color, u, 2.22, .29, office ? .1 : .13, 3.49, office ? .22 : .52, true)
      }
      box(color, x, 3.65, .14, span, .68, .24)
      if (office) {
        box(stone, s * 7.66, 3.6, .24, .6, 7.2, .67, true)
        for (let i = 0; i < 5; i++) {
          const u = s * (i * 1.49 + .78)
          box(steel, u, 5.73, .14, 1.37, 2.25, .25)
          box(glass, u, 5.75, .31, 1.21, 2.08, .14)
          box(stone, u, 4.65, .36, 1.48, .18, .38)
        }
      } else {
        box(color, x, 4.42, .62, span + .16, .17, 1.41, true)
        lamp('#a9eddf', x, 4.29, 1.28, span, .11, .085)
      }
    }
  }
}
