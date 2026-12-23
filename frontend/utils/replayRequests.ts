// A consumer can leave without cancelling a request that another view still needs.
export function createReplayRequests<P, T>(
  keyOf: (params: P) => string, limit: number, ttl: (data: T) => number, now = Date.now
) {
  type Flight = { controller: AbortController; subscribers: number; promise: Promise<T> }
  const values = new Map<string, { data: T; until: number }>()
  const pending = new Map<string, Flight>()
  function peek(params: P) {
    const key = keyOf(params), entry = values.get(key)
    if (entry && entry.until > now()) return entry.data
    values.delete(key)
  }
  function load(params: P, fetcher: (p: P, signal: AbortSignal) => Promise<T>, force = false, signal?: AbortSignal): Promise<T> {
    if (signal?.aborted) return Promise.reject(signal.reason)
    const key = keyOf(params)
    if (force) values.delete(key)
    const cached = peek(params)
    if (cached !== undefined) return Promise.resolve(cached)
    let flight = pending.get(key)
    if (!flight) {
      const controller = new AbortController()
      const promise = Promise.resolve().then(() => {
        controller.signal.throwIfAborted()
        return fetcher(params, controller.signal)
      }).then(data => {
        if (!controller.signal.aborted) {
          if (values.size >= limit) values.delete(values.keys().next().value!)
          values.set(key, { data, until: now() + ttl(data) })
        }
        return data
      }).finally(() => {
        if (pending.get(key)?.controller === controller) pending.delete(key)
      })
      flight = { controller, subscribers: 0, promise }
      pending.set(key, flight)
    }
    const active = flight
    active.subscribers++
    if (!signal) return active.promise
    return new Promise<T>((resolve, reject) => {
      function cancel() {
        reject(signal!.reason)
        if (--active.subscribers === 0 && pending.get(key) === active) {
          pending.delete(key)
          active.controller.abort()
        }
      }
      signal.addEventListener('abort', cancel, { once: true })
      active.promise.then(resolve, reject).finally(() => signal.removeEventListener('abort', cancel))
    })
  }
  return { peek, load }
}
