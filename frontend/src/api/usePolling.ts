import { useCallback, useEffect, useEffectEvent, useRef, useState } from 'react'

interface Answer<T> {
  data: T | null
  /** From the last try. The data of an earlier try stays next to it. */
  error: unknown
}

export interface Polling<T> extends Answer<T> {
  /** When `data` came in, in milliseconds. */
  updatedAt: number | null
  /** Ask now. The answer of a request already running is dropped: it is older. */
  refresh: () => void
  /** Show a change the server already saved, and ask now. `change` may get data that has it. */
  edit: (change: (data: T) => T) => void
}

interface PollingOptions<T> {
  intervalMs?: number
  /** Nothing can change after this answer, so stop asking. `refresh` still works. */
  isFinal?: (answer: Answer<T>) => boolean
}

const EMPTY = { data: null, error: null, updatedAt: null }

/** Ask again and again. A new `key` starts from nothing, a null `key` asks nothing. */
export function usePolling<T>(
  key: string | null,
  load: () => Promise<T>,
  { intervalMs = 10_000, isFinal = () => false }: PollingOptions<T> = {},
): Polling<T> {
  const [state, setState] = useState<Answer<T> & { key: string | null; updatedAt: number | null }>({
    key,
    ...EMPTY,
  })
  const askNow = useRef(() => {})
  const loadLatest = useEffectEvent(load)
  const isLast = useEffectEvent(isFinal)

  useEffect(() => {
    if (key === null) return
    let mounted = true
    let asking = false
    let askAgain = false
    let finished = false
    let timer: ReturnType<typeof setTimeout> | undefined

    async function ask() {
      clearTimeout(timer)
      if (asking) {
        askAgain = true
        return
      }
      asking = true
      askAgain = false
      const answer = await loadLatest().then(
        (data) => ({ data, error: null, updatedAt: Date.now() }),
        (error: unknown) => ({ error }),
      )
      asking = false
      if (!mounted) return
      if (askAgain) {
        void ask()
        return
      }

      setState((last) => ({ ...(last.key === key ? last : { key, ...EMPTY }), ...answer }))
      finished = isLast({ data: null, ...answer })
      if (!finished && !document.hidden) timer = setTimeout(ask, intervalMs)
    }

    function onVisibilityChange() {
      clearTimeout(timer)
      if (!document.hidden && !finished) void ask()
    }

    askNow.current = () => void ask()
    document.addEventListener('visibilitychange', onVisibilityChange)
    void ask()
    return () => {
      mounted = false
      askNow.current = () => {}
      clearTimeout(timer)
      document.removeEventListener('visibilitychange', onVisibilityChange)
    }
  }, [key, intervalMs])

  const refresh = useCallback(() => askNow.current(), [])

  function edit(change: (data: T) => T) {
    setState((last) =>
      last.key === key && last.data !== null ? { ...last, data: change(last.data) } : last,
    )
    refresh()
  }

  const { data, error, updatedAt } = state.key === key ? state : EMPTY
  return { data, error, updatedAt, refresh, edit }
}
