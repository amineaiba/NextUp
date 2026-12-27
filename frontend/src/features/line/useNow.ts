import { useEffect, useState } from 'react'

/** The time, fresh enough to count minutes. */
export function useNow(): number {
  const [now, setNow] = useState(Date.now)

  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 5_000)
    return () => clearInterval(timer)
  }, [])

  return now
}
