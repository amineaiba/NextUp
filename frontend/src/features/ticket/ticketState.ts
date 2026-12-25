import type { EntryPlace } from '../../api/entries'

export type EndReason = 'done' | 'no_show' | 'left' | 'removed' | 'line_ended'

export type TicketState =
  | { kind: 'waiting'; ahead: number; missedOnce: boolean; putBack: boolean }
  | { kind: 'called'; counter: string }
  | { kind: 'over'; reason: EndReason }

/**
 * What the screen shows for an answer of the API. `noShowsAtCall` is the no-show count
 * when this page last saw the client called, or null if it never did.
 */
export function readTicket(place: EntryPlace, noShowsAtCall: number | null): TicketState {
  if (place.status !== 'waiting' && place.status !== 'called') {
    return { kind: 'over', reason: place.status }
  }
  if (place.queue_status === 'ended') return { kind: 'over', reason: 'line_ended' }
  if (place.status === 'called') {
    return { kind: 'called', counter: place.counter_label ?? 'the counter' }
  }
  return {
    kind: 'waiting',
    ahead: place.people_ahead,
    missedOnce: place.no_show_count > 0,
    // Waiting again after a call, and no no-show was counted for it.
    putBack: noShowsAtCall === place.no_show_count,
  }
}
