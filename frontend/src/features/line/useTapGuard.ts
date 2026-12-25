import { useCallback, useLayoutEffect, useRef } from 'react'

const TOO_SOON_MS = 500

/**
 * Ignores taps right after `shown` changed. The second tap of a double tap lands on
 * something the person has not read yet, so it is not a choice.
 */
export function useTapGuard(shown: string) {
  const changedAt = useRef(0)
  useLayoutEffect(() => {
    changedAt.current = performance.now()
  }, [shown])

  return useCallback(
    (action: () => void) => () => {
      if (performance.now() - changedAt.current >= TOO_SOON_MS) action()
    },
    [],
  )
}
