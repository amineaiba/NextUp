import type { ReactNode } from 'react'
import type { EntryPlace } from '../../api/entries'
import { ButtonLink } from '../../ui/Button'
import { MessagePage } from '../../ui/MessagePage'
import type { EndReason } from './ticketState'
import { describeEnd } from './words'

interface EndedTicketProps {
  place: EntryPlace
  reason: EndReason
  notice: ReactNode
}

export function EndedTicket({ place, reason, notice }: EndedTicketProps) {
  const { title, next, again } = describeEnd(reason)
  return (
    <MessagePage
      title={title}
      action={
        again && (
          <ButtonLink to={`/b/${place.business_id}?service=${place.service_id}`}>{again}</ButtonLink>
        )
      }
    >
      <p>{next}</p>
      <p className="mt-4 text-body text-quiet">
        Ticket {place.ticket_number} for <bdi>{place.service_name}</bdi> at{' '}
        <bdi>{place.business_name}</bdi>
      </p>
      <div className="mt-6 text-body">{notice}</div>
    </MessagePage>
  )
}
