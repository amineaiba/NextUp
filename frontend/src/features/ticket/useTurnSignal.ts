import { useEffect, useRef } from 'react'

const TWO_LONG_BUZZES = [400, 150, 400]

/** Tells the client outside the page itself: the tab title, and one vibration at the call. */
export function useTurnSignal(title: string | null, isCalled: boolean) {
  useEffect(() => {
    if (title === null) return
    const before = document.title
    document.title = title
    return () => {
      document.title = before
    }
  }, [title])

  // Null before the first answer: a page opened during a call does not vibrate.
  const wasCalled = useRef<boolean | null>(null)
  useEffect(() => {
    if (title === null) return
    if (isCalled && wasCalled.current === false) navigator.vibrate?.(TWO_LONG_BUZZES)
    wasCalled.current = isCalled
  }, [title, isCalled])
}
