import { act, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { beforeEach, expect, test, vi } from 'vitest'
import type { Account } from '../../api/auth'
import { SessionContext } from '../../api/session'
import { fakeServer } from '../../test/server'
import { LineScreen } from './LineScreen'

const SERVICES = 'GET /services'
const COUNTERS = 'GET /services/s1/counters'
const QUEUE = 'GET /services/s1/queue'
const BOARD = 'GET /queues/q1/entries'
const CURRENT = 'GET /counters/c1/current'
const NEXT = 'POST /counters/c1/next'
const CALL = 'POST /counters/c1/call'

const me = { id: 'a1', name: 'Nadia' }
const free = { id: 'c1', label: 'Counter 1', is_active: true, held_by: null }
const mine = { ...free, held_by: me }
const theirs = { ...free, held_by: { id: 'a2', name: 'Yanis' } }

const person = (ticket_number: number, name: string, status = 'waiting', more = {}) => ({
  id: `e${ticket_number}`,
  ticket_number,
  name,
  status,
  no_show_count: 0,
  counter_label: null,
  called_at: null,
  ...more,
})
const calledAt = () => new Date(Date.now() - 3 * 60_000).toISOString()
const lina = person(1, 'Lina', 'called', { called_at: calledAt(), counter_label: 'Counter 1' })
const omar = person(2, 'Omar')
const sara = person(3, 'Sara')

const working = {
  [SERVICES]: { body: [{ id: 's1', name: 'Checkup' }] },
  [COUNTERS]: { body: [mine] },
  [QUEUE]: { body: { id: 'q1', service_id: 's1', status: 'open' } },
  [BOARD]: { body: [lina, omar, sara] },
  [CURRENT]: { body: lina },
}

// Taps right after a change are ignored, so each test moves this clock.
beforeEach(() => void vi.useFakeTimers({ toFake: ['performance'] }))
const lookAtIt = () => vi.advanceTimersByTime(600)

function open(role: Account['role'] = 'staff') {
  const account = { ...me, role, business_id: 'b1', email: 'n@clinic.dz' }
  const session = { account, ended: null, signIn: vi.fn(), signOut: vi.fn() }
  const router = createMemoryRouter([{ path: '/work', Component: LineScreen }], {
    initialEntries: ['/work'],
  })
  render(
    <SessionContext value={session}>
      <RouterProvider router={router} />
    </SessionContext>,
  )
}

const button = (name: string | RegExp) => screen.findByRole('button', { name })
async function press(name: string | RegExp) {
  const target = await button(name)
  lookAtIt()
  await userEvent.click(target)
}
const atCounter = (name: string) =>
  waitFor(() =>
    expect(
      within(screen.getByRole('region', { name: 'At your counter' })).getByRole('heading'),
    ).toHaveAccessibleName(name),
  )
const pollNow = () => act(async () => document.dispatchEvent(new Event('visibilitychange')))

test('a taken counter is only taken over after a question', async () => {
  const server = fakeServer({
    ...working,
    [COUNTERS]: { body: [theirs] },
    'POST /counters/c1/hold': { body: mine },
  })
  open()
  await press('Counter 1 Yanis is here')
  expect(screen.getByRole('dialog', { name: 'Take over Counter 1?' })).toBeVisible()
  expect(server.count('POST /counters/c1/hold')).toBe(0)

  await press('Take over Counter 1')
  await atCounter('1 Lina')
  expect(server.bodyOf('POST /counters/c1/hold')).toEqual({ take_over: true })
})

test('several services: choose one, then a counter', async () => {
  fakeServer({
    ...working,
    [SERVICES]: { body: [{ id: 's1', name: 'Checkup' }, { id: 's2', name: 'Blood tests' }] },
    [COUNTERS]: { body: [free] },
    'GET /services/s2/counters': { body: [] },
    'POST /counters/c1/hold': { body: mine },
  })
  open()
  await userEvent.click(await screen.findByRole('link', { name: 'Checkup' }))
  await press('Counter 1 Free')
  await atCounter('1 Lina')
})

test('a double tap calls one client, and sends the client who was on the screen', async () => {
  const server = fakeServer({ ...working, [NEXT]: { body: { ...omar, status: 'called' } } })
  open()
  await atCounter('1 Lina')
  expect(screen.getByText('Called 3 minutes ago')).toBeVisible()
  server.answers[CURRENT] = { body: { ...omar, status: 'called', called_at: calledAt() } }
  server.answers[BOARD] = { body: [{ ...omar, status: 'called' }, sara] }

  await press('Finish and call next')
  await atCounter('2 Omar')
  // The server already answered, so only the clock tells this is still the same tap.
  await userEvent.click(await button('Finish and call next'))
  expect(server.count(NEXT)).toBe(1)
  expect(server.bodyOf(NEXT)).toEqual({ finishes: 'e1' })

  await press('Finish and call next')
  expect(server.count(NEXT)).toBe(2)
})

test('the main button says what it will do', async () => {
  const server = fakeServer({ ...working, [BOARD]: { body: [lina] } })
  open()
  expect(await button('Finish')).toBeVisible()

  server.answers[CURRENT] = { body: null }
  server.answers[BOARD] = { body: [] }
  await pollNow()
  expect(await button('Call next')).toHaveAttribute('aria-disabled', 'true')
  expect(screen.getByText(/The line is empty/)).toBeVisible()
  await press('Call next')
  expect(server.count(NEXT)).toBe(0)

  server.answers[QUEUE] = { status: 404 }
  await pollNow()
  expect(await button('Open the line')).toBeVisible()
})

test('says it when nobody was called', async () => {
  const server = fakeServer({ ...working, [NEXT]: { body: null } })
  open()
  await atCounter('1 Lina')
  server.answers[CURRENT] = { body: null }
  server.answers[BOARD] = { body: [] }
  await press('Finish and call next')
  expect(await screen.findByText(/Nobody was called/, { ignore: '[role=status]' })).toBeVisible()
})

test('a client who joined after the last poll is still in the line at a no-show', async () => {
  const joined = { ...person(9, 'Walid'), status: 'called' }
  const server = fakeServer({
    ...working,
    [CURRENT]: { body: null },
    [NEXT]: { body: joined },
    'POST /counters/c1/no-show': { body: { ...joined, status: 'waiting' } },
  })
  open()
  await button('Call next')
  server.answers[CURRENT] = 'offline'
  await press('Call next')
  await atCounter('9 Walid')
  await press('No-show')
  expect(
    await screen.findByText('9 Walid moved to the last place.', { ignore: '[role=status]' }),
  ).toBeVisible()
})

test('a poll from before the action does not bring the old client back', async () => {
  let answerPoll = (_: { body: unknown }) => {}
  const server = fakeServer({ ...working, [NEXT]: { body: { ...omar, status: 'called' } } })
  open()
  await atCounter('1 Lina')
  server.answers[CURRENT] = new Promise((resolve) => (answerPoll = resolve))
  await pollNow()

  await press('Finish and call next')
  await atCounter('2 Omar')
  server.answers[CURRENT] = 'offline'
  await act(async () => answerPoll({ body: lina }))
  await atCounter('2 Omar')
})

test('no-show and put back say where the client went', async () => {
  const server = fakeServer({
    ...working,
    'POST /counters/c1/no-show': { body: { ...lina, status: 'waiting' } },
    'POST /counters/c1/put-back': { body: { ...lina, status: 'no_show' } },
  })
  const seen = (text: string) => screen.findByText(text, { ignore: '[role=status]' })
  open()
  await atCounter('1 Lina')
  await press('No-show')
  expect(await seen('1 Lina moved to the last place.')).toBeVisible()
  expect(server.bodyOf('POST /counters/c1/no-show')).toEqual({ entry_id: 'e1' })

  await atCounter('1 Lina')
  await press('Put back')
  expect(await seen('1 Lina is out of the line again.')).toBeVisible()
})

test.each([
  ['a refusal', { status: 409 }],
  ['an answer with another client', { body: lina }],
])('call now, a colleague was first (%s): says who was not called', async (_case, answer) => {
  const server = fakeServer({ ...working, [CALL]: answer })
  open()
  await press('3 Sara')
  await press('Finish and call this client')
  expect(await screen.findByRole('alert')).toHaveTextContent('3 Sara was not called.')
  await atCounter('1 Lina')
  expect(server.bodyOf(CALL)).toEqual({ entry_id: 'e3', finishes: 'e1' })
})

test('a client called by a colleague leaves the open sheet', async () => {
  const server = fakeServer({ ...working })
  open()
  await press('2 Omar')
  expect(screen.getByRole('dialog', { name: '2 Omar' })).toBeVisible()
  const elsewhere = { ...omar, status: 'called', counter_label: 'Counter 2' }
  server.answers[BOARD] = { body: [lina, elsewhere, sara] }
  await pollNow()
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  expect(screen.getByText('Counter 2')).toBeVisible()
})

test('out clients can be called, and a client can be removed', async () => {
  const out = person(4, 'Walid', 'no_show', { no_show_count: 2 })
  const server = fakeServer({
    ...working,
    [CURRENT]: { body: null },
    [BOARD]: { body: [omar, out] },
    [CALL]: { status: 409 },
    'POST /entries/e2/remove': { body: { ...omar, status: 'removed' } },
  })
  open()
  await press('4 Walid Missed 2 turns')
  await press('Call now')
  expect(await screen.findByRole('alert')).toHaveTextContent(/new number in the line/)
  expect(server.bodyOf(CALL)).toEqual({ entry_id: 'e4', finishes: null })

  await press('2 Omar')
  server.answers[BOARD] = { body: [out] }
  await press('Remove from the line')
  await waitFor(() => expect(screen.queryByRole('button', { name: '2 Omar' })).toBeNull())
})

test('adding a client shows their number, and keeps the name when it fails', async () => {
  const server = fakeServer({ ...working, 'POST /queues/q1/entries': 'offline' })
  open()
  await press('Add a client')
  await press('Add to the line')
  expect(screen.getByLabelText('Name')).toHaveAccessibleDescription(/Write a name/)
  expect(server.count('POST /queues/q1/entries')).toBe(0)

  await userEvent.type(screen.getByLabelText('Name'), ' Walid ')
  await press('Add to the line')
  expect(await screen.findByRole('alert')).toHaveTextContent(/No connection/)

  server.answers['POST /queues/q1/entries'] = { status: 201, body: person(41, 'Walid') }
  await press('Add to the line')
  const sheet = await screen.findByRole('dialog', { name: 'Tell Walid their number' })
  expect(within(sheet).getByText('41')).toBeVisible()
  expect(server.bodyOf('POST /queues/q1/entries')).toEqual({ name: 'Walid' })
  await press('Done')
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
})

test('adding after the line ended says so and keeps the name', async () => {
  const server = fakeServer({ ...working })
  open()
  await press('Add a client')
  await userEvent.type(screen.getByLabelText('Name'), 'Walid')
  server.answers[QUEUE] = { status: 404 }
  await pollNow()
  await press('Add to the line')
  expect(await screen.findByRole('alert')).toHaveTextContent('The line takes no new clients now.')
  expect(screen.getByLabelText('Name')).toHaveValue('Walid')
})

test.each(['Options', 'End the line'])(
  'a new line opened by a colleague closes a sheet of the old one: %s',
  async (last) => {
    const server = fakeServer({ ...working, 'GET /queues/q2/entries': { body: [sara] } })
    open()
    await press('Options')
    if (last !== 'Options') await press(last)
    server.answers[QUEUE] = { body: { id: 'q2', service_id: 's1', status: 'open' } }
    await pollNow()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(
      screen.getByText(/That line has already ended/, { ignore: '[role=status]' }),
    ).toBeVisible()

    // Asked again, it is about the new line.
    await press('Options')
    await press('End the line')
    expect(screen.getByRole('dialog')).toHaveTextContent('1 client still waits')
  },
)

test('ending asks first, says who still waits, and keeps the client at the counter', async () => {
  const server = fakeServer({
    ...working,
    'POST /queues/q1/end': { body: { id: 'q1', service_id: 's1', status: 'ended' } },
  })
  open()
  await press('Options')
  await press('End the line')
  const question = screen.getByRole('dialog', { name: 'End the line?' })
  expect(question).toHaveTextContent('2 clients still wait')
  expect(server.count('POST /queues/q1/end')).toBe(0)

  server.answers[QUEUE] = { status: 404 }
  await press('End the line')
  expect(await button('Finish')).toBeVisible()
  await atCounter('1 Lina')
  expect(screen.queryByText('2 waiting')).not.toBeInTheDocument()
})

test.each([
  ['Yanis took over Counter 1.', theirs],
  ['Counter 1 was turned off.', { ...free, is_active: false }],
  ['You left Counter 1 in another tab.', free],
])('a lost counter goes back to the choice: %s', async (reason, counter) => {
  const other = { ...free, id: 'c2', label: 'Counter 2' }
  const server = fakeServer({ ...working, [NEXT]: { status: 403 } })
  open()
  await atCounter('1 Lina')
  server.answers[COUNTERS] = { body: [counter, other] }
  server.answers[CURRENT] = { status: 403 }
  await press('Finish and call next')
  expect(await button('Counter 2 Free')).toBeVisible()
  expect(screen.getByText(reason, { exact: false })).toBeVisible()
})

test('nothing to run: the owner gets a link to setup, staff ask the owner', async () => {
  const server = fakeServer({ [SERVICES]: { body: [] } })
  open('owner')
  expect(await screen.findByRole('heading', { name: 'No services yet' })).toBeVisible()
  expect(screen.getByRole('link', { name: 'Go to setup' })).toHaveAttribute('href', '/setup')

  server.answers[SERVICES] = working[SERVICES]
  server.answers[COUNTERS] = { body: [{ ...free, is_active: false }] }
  open('staff')
  expect(await screen.findByRole('heading', { name: 'No counter for Checkup' })).toBeVisible()
  expect(screen.getByText(/Ask the owner to add a counter/)).toBeVisible()
})
