import { expect, test } from 'vitest'
import type { EntryPlace } from '../../api/entries'
import { readTicket } from './ticketState'

const place: EntryPlace = {
  id: 'e1',
  ticket_number: 128,
  status: 'waiting',
  queue_status: 'open',
  people_ahead: 3,
  no_show_count: 0,
  business_id: 'b1',
  business_name: 'Clinic',
  service_id: 's1',
  service_name: 'Checkup',
  counter_label: null,
}

test('waiting', () => {
  const plain = { kind: 'waiting', ahead: 3, missedOnce: false, putBack: false }
  expect(readTicket(place, null)).toEqual(plain)
  expect(readTicket({ ...place, queue_status: 'stopped' }, null)).toEqual(plain)
})

test('waiting after a call: a no-show counts one more, a put back does not', () => {
  const missed = { ...place, no_show_count: 1 }
  expect(readTicket(place, 0)).toMatchObject({ missedOnce: false, putBack: true })
  expect(readTicket(missed, 0)).toMatchObject({ missedOnce: true, putBack: false })
  expect(readTicket(missed, 1)).toMatchObject({ missedOnce: true, putBack: true })
})

test('called', () => {
  const called = { ...place, status: 'called', counter_label: 'Counter A' } as const
  expect(readTicket(called, null)).toEqual({ kind: 'called', counter: 'Counter A' })
})

test('over: an ended line ends only the tickets that were still active', () => {
  const end = (status: EntryPlace['status']) =>
    readTicket({ ...place, status, queue_status: 'ended' }, null)
  expect(end('waiting')).toEqual({ kind: 'over', reason: 'line_ended' })
  expect(end('called')).toEqual({ kind: 'over', reason: 'line_ended' })
  expect(end('done')).toEqual({ kind: 'over', reason: 'done' })
})
