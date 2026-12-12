import type { BatterReport, BatterReportOptions, BatterReportQuery } from '~/types/batterReport'

const storageKey = 'petehub.batter-period-report.snapshots.v2'
type Snapshot = { key: string; report: BatterReport }

function storedSnapshots(): Snapshot[] {
  try {
    const value: unknown = JSON.parse(sessionStorage.getItem(storageKey) || '[]')
    return Array.isArray(value) ? value : []
  } catch {
    return []
  }
}

function saveSnapshot(key: string, report: BatterReport) {
  try {
    sessionStorage.setItem(storageKey, JSON.stringify([
      { key, report }, ...storedSnapshots().filter(snapshot => snapshot.key !== key)
    ].slice(0, 4)))
  } catch {
    // The report remains available in memory if session storage is blocked or full.
  }
}

function httpStatus(error: unknown) {
  const value = error as { statusCode?: number; response?: { status?: number } } | null
  return value?.statusCode ?? value?.response?.status
}

export function useBatterPeriodReport(query: ComputedRef<BatterReportQuery>) {
  const api = useApi()
  const options = shallowRef<BatterReportOptions | null>(null)
  const snapshot = shallowRef<Snapshot | null>(null)
  const key = computed(() => JSON.stringify(query.value))
  const report = computed(() => snapshot.value?.key === key.value ? snapshot.value.report : null)
  const pending = ref(true)
  const error = ref('')
  const stale = computed(() => Boolean(error.value && report.value))
  let controller: AbortController | null = null
  let generation = 0

  async function load(refresh = false) {
    const request = ++generation
    controller?.abort()
    controller = new AbortController()
    const { signal } = controller
    const captured = { ...query.value }
    const requestKey = key.value
    const isCurrent = () => request === generation && requestKey === key.value && !signal.aborted
    pending.value = true
    error.value = ''
    try {
      let meta = options.value
      if (!meta || meta.year !== captured.year || refresh) {
        meta = await api.batterReportOptions(captured.year, signal)
      }
      if (!isCurrent()) return
      let result: BatterReport
      try {
        result = await api.batterReport({ ...captured, source_version: meta.source_version }, signal)
      } catch (failure) {
        if (httpStatus(failure) !== 409 || !isCurrent()) throw failure
        meta = await api.batterReportOptions(captured.year, signal)
        if (!isCurrent()) return
        result = await api.batterReport({ ...captured, source_version: meta.source_version }, signal)
      }
      if (!isCurrent()) return
      if (result.year !== captured.year || result.batter_id !== captured.batter_id ||
          result.source_version !== meta.source_version || result.period !== captured.period ||
          result.baseline !== captured.baseline || result.context.hand !== captured.hand ||
          result.context.family !== captured.family || result.context.count !== captured.count) {
        throw new Error('Report scope mismatch')
      }
      options.value = meta
      if (report.value?.source_version !== result.source_version || stale.value) {
        snapshot.value = { key: requestKey, report: result }
      }
      saveSnapshot(requestKey, result)
    } catch (failure) {
      if (!isCurrent()) return
      const status = httpStatus(failure)
      if (status === 401 || status === 403) {
        snapshot.value = null
        error.value = '登入後才能讀取報告。'
        return
      }
      const canReuse = status !== 404 && status !== 422
      if (!canReuse) snapshot.value = null
      if (canReuse && !report.value) {
        const lastGood = storedSnapshots().find(item => item?.key === requestKey &&
          item.report?.batter_id === captured.batter_id && item.report.year === captured.year &&
          ['batter-period-report-v2', 'batter-period-report-v3', 'batter-period-report-v4'].includes(item.report.version))
        snapshot.value = lastGood ?? null
      }
      const data = (failure as { data?: { detail?: unknown } } | null)?.data
      error.value = typeof data?.detail === 'string' ? data.detail : '目前無法讀取報告，請重試。'
    } finally {
      if (isCurrent()) pending.value = false
    }
  }

  onMounted(() => { void load() })
  watch(key, () => { if (import.meta.client) void load() })
  useAutoRefresh(() => load(true))
  onBeforeUnmount(() => { ++generation; controller?.abort() })
  return { report, options, pending, error, stale, refresh: () => load(true) }
}
