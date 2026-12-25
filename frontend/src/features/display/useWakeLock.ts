import { useEffect } from 'react'

/** Keeps the screen on, where the browser can (it needs https). */
export function useWakeLock(): void {
  useEffect(() => {
    let lock: WakeLockSentinel | undefined
    let mounted = true

    // The browser drops the lock when the page is hidden, so ask again each time.
    async function keepAwake() {
      if (document.hidden || !('wakeLock' in navigator)) return
      try {
        const granted = await navigator.wakeLock.request('screen')
        if (mounted) lock = granted
        else void granted.release()
      } catch {
        // Refused, for example on low battery. The display works without it.
      }
    }

    void keepAwake()
    document.addEventListener('visibilitychange', keepAwake)
    return () => {
      mounted = false
      document.removeEventListener('visibilitychange', keepAwake)
      void lock?.release()
    }
  }, [])
}
