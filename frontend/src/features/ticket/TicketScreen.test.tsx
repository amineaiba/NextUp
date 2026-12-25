import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { expect, test, vi } from 'vitest'
import { readSavedEntry, saveEntry } from '../../api/savedEntry'
import { fakeServer } from '../../test/server'
import { TicketScreen } from './TicketScreen'

const TICKET = 'GET /public/entries/e1'
const LEAVE = 'POST /public/entries/e1/leave'
const place = {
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
const waiting = { body: place }
const called = { body: { ...place, status: 'called', people_ahead: 0, counter_label: 'Counter A' } }
const left = { body: { ...place, status: 'left', people_ahead: 0 } }

function openTicket() {
  const router = createMemoryRouter([{ path: '/t/:entryId', Component: TicketScreen }], {
    initialEntries: ['/t/e1'],
  })
  render(<RouterProvider router={router} />)
}

const pollNow = () => act(async () => document.dispatchEvent(new Event('visibilitychange')))
const said = () => screen.getByRole('status')
const number = () => screen.findByRole('heading', { name: 'Your number 128' })
const button = (name: string) => screen.getByRole('button', { name })

test('shows the number and the people ahead, and keeps them when the connection drops', async () => {
  const server = fakeServer({ [TICKET]: waiting })
  openTicket()
  expect(await number()).toBeVisible()
  expect(said()).toHaveTextContent('3 people ahead of you.')

  server.answers[TICKET] = 'offline'
  await pollNow()
  expect(screen.getByText(/Not updated since/)).toBeVisible()
  expect(screen.getByText('3 people ahead of you')).toBeVisible()

  server.answers[TICKET] = { body: { ...place, people_ahead: 0 } }
  await pollNow()
  expect(screen.getByText('You are next')).toBeVisible()
  expect(screen.queryByText(/Not updated since/)).not.toBeInTheDocument()
})

test('the call: number, counter, tab title, a full sentence and one vibration', async () => {
  const vibrate = vi.fn()
  vi.stubGlobal('navigator', Object.assign(Object.create(navigator), { vibrate }))
  const server = fakeServer({ [TICKET]: waiting })
  openTicket()
  await number()

  server.answers[TICKET] = called
  await pollNow()
  await pollNow()
  expect(await number()).toBeVisible()
  expect(screen.getByText('Counter A')).toBeVisible()
  expect(said()).toHaveTextContent('It is your turn. Go to Counter A.')
  expect(document.title).toBe('Your turn, go to Counter A')
  expect(vibrate).toHaveBeenCalledTimes(1)

  server.answers[TICKET] = waiting
  await pollNow()
  expect(said()).toHaveTextContent('You are back in the line. You kept your place. 3 people')
  expect(document.title).toBe('Ticket 128')
})

test('after a no-show: says the last place and the risk of a second one', async () => {
  fakeServer({ [TICKET]: { body: { ...place, no_show_count: 1 } } })
  openTicket()
  await number()
  const reason = /moved to the last place.*miss your turn again/
  expect(screen.getByText(reason, { ignore: '[role=status]' })).toBeVisible()
  expect(said()).toHaveTextContent(reason)
})

test.each([
  ['done', {}, 'Your turn is finished', null],
  ['no_show', { queue_status: 'ended' }, 'You are out of the line', 'Join again'],
  ['left', {}, 'You left the line', 'Join again'],
  ['removed', {}, 'The staff took you out of the line', 'Join again'],
  ['waiting', { queue_status: 'ended' }, 'This line has ended', 'See the open lines'],
])('over (%s %o): its own page, forgotten, no more requests', async (status, more, title, again) => {
  saveEntry('b1', 'e1')
  const server = fakeServer({ [TICKET]: { body: { ...place, status, ...more } } })
  openTicket()
  expect(await screen.findByRole('heading', { name: title })).toBeVisible()
  expect(said()).toHaveTextContent(title)
  await waitFor(() => expect(readSavedEntry('b1')).toBeNull())

  const link = screen.queryByRole('link')
  if (again) expect(link).toHaveAccessibleName(again)
  if (again) expect(link).toHaveAttribute('href', '/b/b1?service=s1')
  else expect(link).not.toBeInTheDocument()

  await pollNow()
  expect(server.count(TICKET)).toBe(1)
})

test('leaving asks first, sends once and forgets the ticket, even if the refresh fails', async () => {
  saveEntry('b1', 'e1')
  let answerLeave = (_: typeof left) => {}
  const slowLeave = new Promise<typeof left>((resolve) => (answerLeave = resolve))
  const server = fakeServer({ [TICKET]: waiting, [LEAVE]: slowLeave })
  openTicket()
  await number()

  await userEvent.click(button('Leave the line'))
  expect(screen.getByRole('dialog', { name: 'Leave the line?' })).toBeVisible()
  await userEvent.click(button('Stay in the line'))
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  expect(server.count(LEAVE)).toBe(0)

  await userEvent.click(button('Leave the line'))
  const confirm = screen.getAllByRole('button', { name: 'Leave the line' }).at(-1)!
  await userEvent.dblClick(confirm)
  server.answers[TICKET] = 'offline'
  await act(async () => answerLeave(left))

  expect(await screen.findByRole('heading', { name: 'You left the line' })).toBeVisible()
  expect(server.count(LEAVE)).toBe(1)
  expect(readSavedEntry('b1')).toBeNull()
})

test('leaving that fails says so, and one that comes too late shows how it ended', async () => {
  const server = fakeServer({ [TICKET]: waiting, [LEAVE]: 'offline' })
  openTicket()
  await number()
  await userEvent.click(button('Leave the line'))
  const confirm = screen.getAllByRole('button', { name: 'Leave the line' }).at(-1)!
  await userEvent.click(confirm)
  expect(await screen.findByRole('alert')).toHaveTextContent('No connection')

  server.answers[LEAVE] = { status: 409 }
  server.answers[TICKET] = { body: { ...place, status: 'removed' } }
  await userEvent.click(confirm)
  expect(await screen.findByRole('heading', { name: /The staff took you out/ })).toBeVisible()
})

test('while leaving runs only a call closes the question, and a late error is not kept', async () => {
  let answerLeave = (_: 'offline') => {}
  const slowLeave = new Promise<'offline'>((resolve) => (answerLeave = resolve))
  const server = fakeServer({ [TICKET]: waiting, [LEAVE]: slowLeave })
  openTicket()
  await number()
  await userEvent.click(button('Leave the line'))
  await userEvent.click(screen.getAllByRole('button', { name: 'Leave the line' }).at(-1)!)

  const dialog = screen.getByRole('dialog')
  await userEvent.click(button('Stay in the line'))
  fireEvent(dialog, new Event('cancel', { cancelable: true }))
  await userEvent.click(dialog)
  expect(dialog).toBeVisible()

  server.answers[TICKET] = called
  await pollNow()
  expect(dialog).not.toBeVisible()
  expect(screen.getByText('Counter A')).toBeVisible()

  await act(async () => answerLeave('offline'))
  server.answers[TICKET] = waiting
  await pollNow()
  expect(dialog).not.toBeVisible()
  await userEvent.click(button('Leave the line'))
  expect(dialog).toBeVisible()
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
})

test('out after two no-shows, then called again: the page turns to the call', async () => {
  saveEntry('b1', 'e1')
  const out = { body: { ...place, status: 'no_show', no_show_count: 2, people_ahead: 0 } }
  const server = fakeServer({ [TICKET]: out })
  openTicket()
  expect(await screen.findByRole('heading', { name: 'You are out of the line' })).toBeVisible()

  server.answers[TICKET] = called
  await pollNow()
  expect(await number()).toBeVisible()
  expect(said()).toHaveTextContent('It is your turn. Go to Counter A.')
  expect(document.documentElement).toHaveAttribute('data-rising')
  expect(readSavedEntry('b1')).toBe('e1')
})

test('an unknown ticket has a clear page', async () => {
  fakeServer({ [TICKET]: { status: 404 } })
  openTicket()
  expect(await screen.findByRole('heading', { name: 'We cannot find this ticket' })).toBeVisible()
})
