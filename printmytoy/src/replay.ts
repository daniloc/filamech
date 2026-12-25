// The native worker can finish and cache the proof while a visitor's live
// stream is still stalled on the preview. Rejoin that same job once. A
// cache-only request cannot start CAD and cannot replace a live rejection.
export async function withCheckedReplay<T>(
  payload: string,
  signal: AbortSignal | undefined,
  live: () => Promise<T>,
  decode: (response: Response) => Promise<T>,
  delay = 15000
): Promise<T> {
  const stop = new AbortController()
  const cancel = () => stop.abort()
  signal?.throwIfAborted()
  signal?.addEventListener('abort', cancel, { once: true })
  let timer: ReturnType<typeof setTimeout> | undefined
  try {
    const replay = new Promise<T>((resolve) => {
      timer = setTimeout(async () => {
        try {
          const response = await fetch('/live/armor?checked=1', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: payload,
            signal: stop.signal,
          })
          if (response.ok && response.headers.get('X-Geometry-Cache') === 'hit') {
            const result = await decode(response)
            if (!stop.signal.aborted) resolve(result)
          }
        } catch {
          // The live request still owns error reporting and the deadline.
        }
      }, delay)
    })
    return await Promise.race([live(), replay])
  } finally {
    clearTimeout(timer)
    signal?.removeEventListener('abort', cancel)
    cancel()
  }
}
