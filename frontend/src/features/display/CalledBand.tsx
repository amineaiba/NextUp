import { type CSSProperties, useState } from 'react'
import type { DisplayCall } from '../../api/display'
import { fitLabel } from './fit'

interface CalledBandProps {
  call: DisplayCall
  /** Called since the last answer, so the yellow rises. */
  fresh: boolean
}

export function CalledBand({ call, fresh }: CalledBandProps) {
  // Decided once: a band that moves down the list must not rise again.
  const [rises] = useState(fresh)
  const digits = { '--digits': String(call.ticket_number).length } as CSSProperties

  return (
    <li className="display-band">
      <div className={`display-band-fill bg-signal ${rises ? 'display-rise' : ''}`}>
        <span className="display-number font-strong" style={digits}>
          {call.ticket_number}
        </span>{' '}
        <span className="display-counter font-control" style={fitLabel(call.counter_label)}>
          {call.counter_label}
        </span>
      </div>
    </li>
  )
}
