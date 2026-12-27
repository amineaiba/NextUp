import type { EntryPlace } from '../../api/entries'
import { Button, ButtonLink } from '../../ui/Button'
import { MessagePage } from '../../ui/MessagePage'

interface SavedTicketProps {
  ticket: EntryPlace
  /** Missing when no other line is open. */
  onJoinAnother?: () => void
}

export function SavedTicket({ ticket, onJoinAnother }: SavedTicketProps) {
  return (
    <MessagePage
      title={`You have ticket ${ticket.ticket_number}`}
      action={
        <>
          {onJoinAnother && (
            <Button look="secondary" onClick={onJoinAnother}>
              Join another line
            </Button>
          )}
          <ButtonLink to={`/t/${ticket.id}`}>Go to my ticket</ButtonLink>
        </>
      }
    >
      <p>
        You are already in the line for <bdi>{ticket.service_name}</bdi>.
      </p>
    </MessagePage>
  )
}
