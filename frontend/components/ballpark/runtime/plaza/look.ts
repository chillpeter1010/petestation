// V1 indices are persisted. Append options rather than reordering the existing ones.
export const cuts = ['光頭', '平頭', '短髮', '側分', '捲髮', '中長髮', '長髮']
export const beards = ['無', '鬍渣', '山羊鬍', '落腮鬍']
export const faces = ['原型', '長臉', '圓臉', '方臉', '鵝蛋臉']
export const builds = ['精瘦', '標準', '運動', '壯碩', '厚實']
export const hairColors = ['#191615', '#41251a', '#804733', '#b48652', '#8d8c87']
export const tones = ['#f3c7a3', '#d6a17e', '#b37653', '#875438', '#613a2a', '#412718']

export function initialLook() {
  return {
    team: '', away: false, stripes: false, cap: true,
    longPants: false, shoes: 'team', face: 0, hair: 2, beard: 0, hairColor: 0, tone: 2,
    build: 2, jaw: 0, nose: 0, eyes: 0, mouth: 0, brow: 0, cheek: 0
  }
}
export type Look = ReturnType<typeof initialLook>
export type SavedLook = Look & { version: 1 }
export type StyledLook = Look & { primary: string; accent: string }

export function readLook(saved: SavedLook | null | undefined, knownTeam: (team: string) => boolean): Look | null {
  if (!saved || saved.version !== 1) return null
  const { version, ...value } = saved
  if (typeof value.team !== 'string' || (value.team && !knownTeam(value.team))) return null
  if (!['team', 'white', 'black'].includes(value.shoes)) return null
  if (![value.away, value.stripes, value.cap, value.longPants].every(v => typeof v === 'boolean')) return null
  const limits = { hair: cuts, beard: beards, face: faces, build: builds, hairColor: hairColors, tone: tones }
  for (const key of Object.keys(limits) as (keyof typeof limits)[]) {
    if (!Number.isInteger(value[key]) || !limits[key][value[key]]) return null
  }
  const sliders = [value.jaw, value.nose, value.eyes, value.mouth, value.brow, value.cheek]
  if (!sliders.every(v => Number.isInteger(v) && Math.abs(v) <= 100 && v % 5 === 0)) return null
  return value
}
