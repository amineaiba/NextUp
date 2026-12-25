import { useParams } from 'react-router'
import { LoadingPage, LoadProblemPage, MessagePage } from '../../ui/MessagePage'
import { StaleNotice } from '../../ui/Notice'
import { ActiveTicket } from './ActiveTicket'
import { EndedTicket } from './EndedTicket'
import { LeaveLine } from './LeaveLine'
import { useTicket } from './useTicket'
import { useTurnSignal } from './useTurnSignal'
import { sayState, titleOf } from './words'

export function TicketScreen() {
  const { entryId = '' } = useParams()
  return <Ticket key={entryId} entryId={entryId} />
}

function Ticket({ entryId }: { entryId: string }) {
  const { ticket, isUnknown, sawTheCall, failed, updatedAt, refresh, markLeft } =
    useTicket(entryId)
  useTurnSignal(ticket && titleOf(ticket.state, ticket.place), ticket?.state.kind === 'called')

  function renderScreen() {
    if (isUnknown) {
      return (
        <MessagePage title="We cannot find this ticket">
          <p>The address may be wrong. Scan the QR code of the business to join its line.</p>
        </MessagePage>
      )
    }
    if (!ticket) return failed ? <LoadProblemPage onRetry={refresh} /> : <LoadingPage />

    const { place, state } = ticket
    const notice = failed && <StaleNotice updatedAt={updatedAt} />
    if (state.kind === 'over') {
      return <EndedTicket place={place} reason={state.reason} notice={notice} />
    }
    return (
      <ActiveTicket
        place={place}
        state={state}
        sawTheCall={sawTheCall}
        notice={notice}
        action={
          <LeaveLine
            entryId={entryId}
            during={state.kind}
            onLeft={markLeft}
            onAlreadyOver={refresh}
          />
        }
      />
    )
  }

  return (
    <>
      {/* Outside the screens: it must exist before its text changes, or nothing is read. */}
      <p role="status" className="sr-only">
        {ticket && sayState(ticket.state)}
      </p>
      {renderScreen()}
    </>
  )
}
