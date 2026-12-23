export async function loadPart<T>(name: string, load: () => Promise<T>): Promise<T> {
  try {
    return await load()
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error)
    throw new Error(`${name} · ${message}`, { cause: error })
  }
}
