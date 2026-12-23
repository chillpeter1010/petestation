import type { LocationQuery } from 'vue-router'

export const PANEL_QUERY_KEYS = ['object','year','player','game','date','mode'] as const
export function baseWalkQuery(query: LocationQuery): LocationQuery {
  const result={...query}
  for(const key of PANEL_QUERY_KEYS)delete result[key]
  return result
}
export function safeWalkReturn(path: unknown): path is string {
  if(typeof path!=='string' || !path.startsWith('/ballpark/play'))return false
  try {
    const url = new URL(path, 'https://petehub.invalid')
    if (url.origin !== 'https://petehub.invalid') return false
    if (url.pathname === '/ballpark/play') return true
    const room=url.searchParams.get('room'),year=url.searchParams.get('year'),team=url.searchParams.get('team')
    if(room!==null && !['campus','clubhouse','clubhouse-smoking-area','team-office','pitcher-mound',
      'training-lab','video-game-room','batting-cages'].includes(room)) return false
    if(year!==null && !/^202[1-6]$/.test(year)) return false
    if(team!==null && !/^[A-Z]{2,3}$/.test(team)) return false
    return url.pathname === '/ballpark/play-3d' && !url.hash && url.searchParams.get('view') === 'walk'
      && [...url.searchParams.keys()].every(key => ['view', 'team', 'year', 'room'].includes(key)
        && url.searchParams.getAll(key).length === 1)
  } catch { return false }
}
