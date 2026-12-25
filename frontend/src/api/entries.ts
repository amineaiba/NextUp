import { request } from './client'

export type EntryStatus = 'waiting' | 'called' | 'done' | 'no_show' | 'left' | 'removed'

export interface Entry {
  id: string
  ticket_number: number
  status: EntryStatus
}

export interface EntryPlace extends Entry {
  queue_status: 'open' | 'stopped' | 'ended'
  people_ahead: number
  no_show_count: number
  business_id: string
  business_name: string
  service_id: string
  service_name: string
  counter_label: string | null
}

export function joinQueue(queueId: string, name: string): Promise<Entry> {
  return request(`/public/queues/${encodeURIComponent(queueId)}/join`, {
    method: 'POST',
    body: { name },
  })
}

export function getPlace(entryId: string): Promise<EntryPlace> {
  return request(`/public/entries/${encodeURIComponent(entryId)}`)
}

export function leaveQueue(entryId: string): Promise<Entry> {
  return request(`/public/entries/${encodeURIComponent(entryId)}/leave`, { method: 'POST' })
}

/** Still in a line: waiting for a turn, or called to a counter. */
export function isActive(place: EntryPlace): boolean {
  return (
    place.queue_status !== 'ended' && (place.status === 'waiting' || place.status === 'called')
  )
}

/** Nothing can change any more. Staff can still call a no-show until the line ends. */
export function isFinished(place: EntryPlace): boolean {
  return !isActive(place) && (place.status !== 'no_show' || place.queue_status === 'ended')
}
