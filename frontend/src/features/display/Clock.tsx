import { useEffect, useState } from 'react'
import { formatTime } from './words'

export function Clock() {
  const [time, setTime] = useState(() => formatTime(Date.now()))

  useEffect(() => {
    const timer = setInterval(() => setTime(formatTime(Date.now())), 1000)
    return () => clearInterval(timer)
  }, [])

  return <time className="display-heading shrink-0">{time}</time>
}
