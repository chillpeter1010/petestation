export type HeadshotManifest = {
  mlb_shared_placeholder: boolean
  players: Record<string, { url: string }>
}

export function playerHeadshotSources(id: number | null | undefined, width: number, manifest: HeadshotManifest): string[] {
  if (!Number.isInteger(id) || Number(id) <= 0) return []
  const mlb = `https://img.mlbstatic.com/mlb-photos/image/upload/w_${width},q_auto:best,f_auto/v1/people/${id}/headshot/silo/current`
  const backup = manifest.players[String(id)]?.url
  // A successful shared-placeholder response never fires img.onerror.
  if (manifest.mlb_shared_placeholder) return backup ? [backup] : []
  return [mlb, ...(backup ? [backup] : [])]
}

export function playerScatterHeadshotSources(id: number, manifest: HeadshotManifest): string[] {
  return playerHeadshotSources(id, 80, manifest).flatMap(url => {
    const path = url.match(/^https:\/\/a\.espncdn\.com(\/i\/headshots\/mlb\/players\/full\/\d+\.png)$/)?.[1]
    return path ? [`https://a.espncdn.com/combiner/i?img=${path}&w=80&h=80&scale=crop&cquality=70`, url] : [url]
  })
}
