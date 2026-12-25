import type { CSSProperties } from 'react'
import { useParams } from 'react-router'
import { isUnknown } from '../../api/client'
import { getDisplay } from '../../api/display'
import { usePolling } from '../../api/usePolling'
import { LoadingPage, LoadProblemPage, MessagePage } from '../../ui/MessagePage'
import { Clock } from './Clock'
import './display.css'
import { ServiceBlock } from './ServiceBlock'
import { useIdlePointer } from './useIdlePointer'
import { useWakeLock } from './useWakeLock'
import { describeLatestCall, formatTime } from './words'

const SLOTS_BY_ROWS: Record<number, number> = { 1: 5, 2: 3 }

export function DisplayScreen() {
  const { businessId = '' } = useParams()
  const { data, error, updatedAt, refresh } = usePolling(
    businessId,
    () => getDisplay(businessId),
    { intervalMs: 5000 },
  )
  const pointerIdle = useIdlePointer()
  useWakeLock()

  if (!data) {
    if (isUnknown(error)) {
      return (
        <MessagePage title="We cannot find this business">
          <p>The address may be wrong. Open the display again from the link of the business.</p>
        </MessagePage>
      )
    }
    return error ? <LoadProblemPage onRetry={refresh} /> : <LoadingPage />
  }

  const rows = Math.ceil(data.queues.length / 2)
  const slots = SLOTS_BY_ROWS[rows] ?? 2

  return (
    <main className={`display ${pointerIdle ? 'cursor-none' : ''}`}>
      <header className="flex items-baseline justify-between gap-6">
        <h1 className="display-heading font-strong">{data.name}</h1>
        <Clock />
      </header>

      {data.queues.length > 0 ? (
        <div className="display-services" style={{ '--rows': rows } as CSSProperties}>
          {data.queues.map((queue) => (
            <ServiceBlock key={queue.id} queue={queue} slots={slots} />
          ))}
        </div>
      ) : (
        <div className="display-closed">
          <p className="font-strong">No line is open right now</p>
          <p className="text-quiet">Called numbers show here when a line opens.</p>
        </div>
      )}

      {error !== null && updatedAt !== null && (
        <p className="display-stale bg-floor">
          Not updated since {formatTime(updatedAt)}. Check the internet connection of this screen.
        </p>
      )}
      <p role="status" className="sr-only">
        {describeLatestCall(data.queues)}
      </p>
    </main>
  )
}
