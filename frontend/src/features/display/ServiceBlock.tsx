import { type CSSProperties, useEffect, useId, useRef } from 'react'
import type { DisplayQueue } from '../../api/display'
import { CalledBand } from './CalledBand'
import { isLongName } from './fit'
import { describeHidden, describeWaiting } from './words'

interface ServiceBlockProps {
  queue: DisplayQueue
  /** How many called numbers fit in the block. */
  slots: number
}

/** One service, like a sign: its name on black, the called numbers under it. */
export function ServiceBlock({ queue, slots }: ServiceBlockProps) {
  const id = useId()
  const { called } = queue
  const newest = called[0] ? Date.parse(called[0].called_at) : 0
  const seen = useRef(newest)
  useEffect(() => {
    seen.current = Math.max(seen.current, newest)
  }, [newest])

  const hidden = called.length - slots

  return (
    <section
      aria-labelledby={id}
      className="display-block"
      style={{ '--older': slots - 1 } as CSSProperties}
    >
      <div className="display-rows">
        <div className="display-sign bg-ink text-paper">
          <h2
            id={id}
            className={`line-clamp-2 font-strong ${isLongName(queue.service_name) ? 'display-name-long' : ''}`}
          >
            {queue.service_name}
          </h2>
          <p className="shrink-0">{describeWaiting(queue.waiting)}</p>
        </div>
        {called.length > 0 ? (
          <ul className="contents">
            {called.slice(0, slots).map((call) => (
              <CalledBand
                key={`${call.ticket_number} ${call.called_at}`}
                call={call}
                fresh={Date.parse(call.called_at) > seen.current}
              />
            ))}
          </ul>
        ) : (
          <p className="display-empty text-quiet">Nobody is called right now</p>
        )}
        {hidden > 0 && <p className="display-hidden">{describeHidden(hidden)}</p>}
      </div>
    </section>
  )
}
