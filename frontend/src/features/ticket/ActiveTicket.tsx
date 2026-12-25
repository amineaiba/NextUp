import type { ReactNode } from 'react'
import type { EntryPlace } from '../../api/entries'
import { Page } from '../../ui/Page'
import { TicketNumber } from '../../ui/TicketNumber'
import { CallToCounter } from './CallToCounter'
import { LineOfPeople } from './LineOfPeople'
import type { TicketState } from './ticketState'
import { describeAhead, explainPlace } from './words'

interface ActiveTicketProps {
  place: EntryPlace
  state: Exclude<TicketState, { kind: 'over' }>
  sawTheCall: boolean
  notice: ReactNode
  action: ReactNode
}

/** Waiting and called share this page, so the number stays where it is at the call. */
export function ActiveTicket({ place, state, sawTheCall, notice, action }: ActiveTicketProps) {
  return (
    <Page
      tone={state.kind === 'called' ? 'signal' : 'paper'}
      rises={sawTheCall}
      action={action}
    >
      <p className="text-lead font-control">{place.service_name}</p>
      <h1 className="mt-6">
        <span className="mb-3 block text-lead">Your number</span>{' '}
        <TicketNumber value={place.ticket_number} />
      </h1>
      <div className="mt-8 space-y-6">
        {state.kind === 'called' ? (
          <CallToCounter counter={state.counter} />
        ) : (
          <Waiting state={state} />
        )}
        {notice}
      </div>
    </Page>
  )
}

function Waiting({ state }: { state: Extract<TicketState, { kind: 'waiting' }> }) {
  const reason = explainPlace(state)
  return (
    <>
      <p className="text-headline font-strong text-balance">{describeAhead(state.ahead)}</p>
      <LineOfPeople ahead={state.ahead} />
      {reason ? (
        <p className="text-lead">{reason}</p>
      ) : (
        <p className="text-quiet">Keep this page open. It turns yellow when it is your turn.</p>
      )}
    </>
  )
}
