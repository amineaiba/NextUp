import type { EntryPlace } from '../../api/entries'
import type { EndReason, TicketState } from './ticketState'

type Waiting = Extract<TicketState, { kind: 'waiting' }>

export function describeAhead(ahead: number): string {
  if (ahead === 0) return 'You are next'
  return ahead === 1 ? '1 person ahead of you' : `${ahead} people ahead of you`
}

/** Why the place is not what the client expects, or null. */
export function explainPlace({ putBack, missedOnce }: Waiting): string | null {
  const warning = 'If you miss your turn again, you are out of the line.'
  if (putBack) {
    const kept = 'You are back in the line. You kept your place.'
    return missedOnce ? `${kept} ${warning}` : kept
  }
  return missedOnce ? `You missed your turn, so you moved to the last place. ${warning}` : null
}

const ENDS: Record<EndReason, { title: string; next: string; again?: string }> = {
  done: {
    title: 'Your turn is finished',
    next: 'You can close this page.',
  },
  left: {
    title: 'You left the line',
    next: 'If you join again, you get a new number and the last place.',
    again: 'Join again',
  },
  no_show: {
    title: 'You are out of the line',
    next: 'You missed your turn two times. If you are here now, talk to the staff, or join again to get a new number.',
    again: 'Join again',
  },
  removed: {
    title: 'The staff took you out of the line',
    next: 'If you think this is a mistake, talk to the staff. You can also join again to get a new number.',
    again: 'Join again',
  },
  line_ended: {
    title: 'This line has ended',
    next: 'Your number will not be called. Ask the staff when the line opens again.',
    again: 'See the open lines',
  },
}

export function describeEnd(reason: EndReason) {
  return ENDS[reason]
}

/** The state in full sentences, for a screen reader. */
export function sayState(state: TicketState): string {
  if (state.kind === 'called') return `It is your turn. Go to ${state.counter}.`
  if (state.kind === 'over') return `${ENDS[state.reason].title}. ${ENDS[state.reason].next}`
  const reason = explainPlace(state)
  return `${reason ? `${reason} ` : ''}${describeAhead(state.ahead)}.`
}

export function titleOf(state: TicketState, place: EntryPlace): string {
  return state.kind === 'called'
    ? `Your turn, go to ${state.counter}`
    : `Ticket ${place.ticket_number}`
}
