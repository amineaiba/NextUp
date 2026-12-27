import { useEffect, useState } from 'react'

const IDLE_AFTER_MS = 3000

/** True when the mouse has not moved for a while. */
export function useIdlePointer(): boolean {
  const [idle, setIdle] = useState(false)

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>
    function onMove() {
      setIdle(false)
      clearTimeout(timer)
      timer = setTimeout(() => setIdle(true), IDLE_AFTER_MS)
    }
    onMove()
    document.addEventListener('pointermove', onMove)
    return () => {
      clearTimeout(timer)
      document.removeEventListener('pointermove', onMove)
    }
  }, [])

  return idle
}
