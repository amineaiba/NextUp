import { useEffect, useEffectEvent, useState } from 'react'
import { getCurrent, isNotHeld } from '../../api/counters'
import { getBoard, getLiveQueue } from '../../api/queues'
import { usePolling } from '../../api/usePolling'
import type { LineData } from './lineState'
import type { Workplace } from './usePlaces'

async function loadLine({ service, counter }: Workplace): Promise<LineData> {
  const [queue, current] = await Promise.all([getLiveQueue(service.id), getCurrent(counter.id)])
  return { queue, current, entries: queue ? await getBoard(queue.id) : [] }
}

/** The line as the server knows it, or as an own action just changed it. */
export function useLineData(workplace: Workplace, onLost: () => void) {
  const { data, error, updatedAt, refresh } = usePolling(
    workplace.counter.id,
    () => loadLine(workplace),
    { isFinal: (answer) => isNotHeld(answer.error) },
  )
  const [changed, setChanged] = useState<LineData | null>(null)
  const [seen, setSeen] = useState(data)
  if (seen !== data) {
    setSeen(data)
    setChanged(null)
  }

  const isLost = isNotHeld(error)
  const lose = useEffectEvent(onLost)
  useEffect(() => {
    if (isLost) lose()
  }, [isLost])

  return {
    data: changed ?? data,
    failed: Boolean(error),
    updatedAt,
    refresh,
    /** Show this now, and ask the server for the rest. */
    change: (line: LineData) => {
      setChanged(line)
      refresh()
    },
  }
}
