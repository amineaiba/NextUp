import { act, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { expect, test } from 'vitest'
import { readSavedEntry, saveEntry } from '../../api/savedEntry'
import { fakeServer } from '../../test/server'
import { JoinScreen } from './JoinScreen'

const PAGE = 'GET /public/businesses/b1'
const JOIN = 'POST /public/queues/q1/join'
const TICKET = 'GET /public/entries/e1'

const checkup = { id: 's1', name: 'Checkup', queue_id: 'q1', waiting: 4 }
const xray = { id: 's2', name: 'X-ray', queue_id: 'q2', waiting: 1 }
const joined = { status: 201, body: { id: 'e1', ticket_number: 5, status: 'waiting' } }
const place = {
  id: 'e1',
  ticket_number: 5,
  status: 'waiting',
  queue_status: 'open',
  people_ahead: 4,
  no_show_count: 0,
  business_id: 'b1',
  business_name: 'Clinic',
  service_id: 's1',
  service_name: 'Checkup',
  counter_label: null,
}

const business = (...services: object[]) => ({ body: { name: 'Clinic', services } })

function openPage(address = '/b/b1') {
  const router = createMemoryRouter(
    [
      { path: '/b/:businessId', Component: JoinScreen },
      { path: '/t/:entryId', element: <h1>The ticket</h1> },
    ],
    { initialEntries: [address] },
  )
  render(<RouterProvider router={router} />)
  return router
}

const heading = (name: string) => screen.findByRole('heading', { name })
const nameField = () => screen.findByRole('textbox', { name: 'Your name' })
const joinButton = () => screen.getByRole('button', { name: 'Join the line' })

test('several lines: pick one, and Back returns to the list', async () => {
  fakeServer({ [PAGE]: business(checkup, xray) })
  const router = openPage()

  await userEvent.click(await screen.findByRole('link', { name: 'Checkup 4 waiting' }))
  expect(await heading('Checkup')).toBeVisible()
  expect(await nameField()).toBeVisible()

  await router.navigate(-1)
  expect(await screen.findByRole('link', { name: 'X-ray 1 waiting' })).toBeVisible()
})

test('one line: straight to the name', async () => {
  fakeServer({ [PAGE]: business(checkup) })
  openPage()
  expect(await nameField()).toBeVisible()
  expect(await heading('Checkup')).toBeVisible()
})

test('no line, and no such business', async () => {
  const server = fakeServer({ [PAGE]: business() })
  openPage()
  expect(await heading('The line is closed now')).toBeVisible()

  server.answers['GET /public/businesses/nope'] = { status: 422, body: { detail: [] } }
  openPage('/b/nope')
  expect(await heading('We cannot find this business')).toBeVisible()
})

test('a double tap joins once, remembers the entry and opens the ticket', async () => {
  let answerJoin = (_: typeof joined) => {}
  const slowAnswer = new Promise<typeof joined>((resolve) => (answerJoin = resolve))
  const server = fakeServer({ [PAGE]: business(checkup), [JOIN]: slowAnswer })
  openPage()
  await userEvent.type(await nameField(), '  Yacine ')
  await userEvent.dblClick(joinButton())
  await userEvent.type(await nameField(), '{Enter}')
  answerJoin(joined)

  expect(await heading('The ticket')).toBeVisible()
  expect(server.count(JOIN)).toBe(1)
  expect(server.bodyOf(JOIN)).toEqual({ name: 'Yacine' })
  expect(readSavedEntry('b1')).toBe('e1')
})

test('an empty name sends nothing and says so at the field', async () => {
  const server = fakeServer({ [PAGE]: business(checkup) })
  openPage()
  await userEvent.type(await nameField(), '   ')
  await userEvent.click(joinButton())

  const field = await nameField()
  expect(field).toHaveAccessibleDescription(/Write your name/)
  expect(field).toHaveFocus()
  expect(server.count(JOIN)).toBe(0)
})

test.each([
  ['too many joins', { status: 429, headers: { 'Retry-After': '40' } }, /Wait 40 seconds/],
  ['a line that closed', { status: 404 }, /This line just closed/],
  ['no connection', 'offline' as const, /No connection/],
  ['a broken server', { status: 500 }, /You are not in the line yet/],
])('%s: its own message, and the name stays', async (_case, answer, message) => {
  const server = fakeServer({ [PAGE]: business(checkup), [JOIN]: answer })
  openPage()
  await userEvent.type(await nameField(), 'Yacine')
  await userEvent.click(joinButton())

  expect(await screen.findByRole('alert')).toHaveTextContent(message)
  expect(await nameField()).toHaveValue('Yacine')

  server.answers[JOIN] = joined
  await userEvent.click(joinButton())
  expect(await heading('The ticket')).toBeVisible()
})

test('the line closes while the client types: the form and the name stay', async () => {
  const server = fakeServer({ [PAGE]: business(checkup, xray) })
  openPage('/b/b1?service=s1')
  await userEvent.type(await nameField(), 'Yacine')

  server.answers[PAGE] = business(xray)
  document.dispatchEvent(new Event('visibilitychange'))
  expect(await screen.findByRole('alert')).toHaveTextContent(/This line just closed/)
  expect(await nameField()).toHaveValue('Yacine')
})

test('an active ticket is offered first, then only the other lines', async () => {
  saveEntry('b1', 'e1')
  const blood = { id: 's3', name: 'Blood tests', queue_id: 'q3', waiting: 0 }
  fakeServer({ [PAGE]: business(blood, checkup, xray), [TICKET]: { body: place } })
  openPage('/b/b1?service=s1')

  expect(await heading('You have ticket 5')).toBeVisible()
  expect(screen.getByRole('link', { name: 'Go to my ticket' })).toHaveAttribute('href', '/t/e1')
  await userEvent.click(await screen.findByRole('button', { name: 'Join another line' }))
  expect(await heading('Clinic')).toBeVisible()
  expect(screen.getByRole('link', { name: 'X-ray 1 waiting' })).toBeVisible()
  expect(screen.queryByRole('link', { name: /Checkup/ })).not.toBeInTheDocument()
})

test('another line with the same name is still offered', async () => {
  saveEntry('b1', 'e1')
  fakeServer({
    [PAGE]: business(checkup, { ...xray, name: 'Checkup' }),
    [TICKET]: { body: place },
  })
  openPage()
  await userEvent.click(await screen.findByRole('button', { name: 'Join another line' }))
  expect(await screen.findByText('1 person is waiting at', { exact: false })).toBeVisible()
})

test('an active ticket offers another line only when one is open', async () => {
  saveEntry('b1', 'e1')
  let answerPage = (_: ReturnType<typeof business>) => {}
  const slowPage = new Promise<ReturnType<typeof business>>((resolve) => (answerPage = resolve))
  const server = fakeServer({ [PAGE]: slowPage, [TICKET]: { body: place } })
  const anotherLine = () => screen.queryByRole('button', { name: 'Join another line' })
  const pollNow = () => act(async () => document.dispatchEvent(new Event('visibilitychange')))
  openPage()

  expect(await heading('You have ticket 5')).toBeVisible()
  expect(anotherLine()).not.toBeInTheDocument()

  await act(async () => answerPage(business(checkup)))
  expect(anotherLine()).not.toBeInTheDocument()

  server.answers[PAGE] = business(checkup, xray)
  await pollNow()
  await userEvent.click(await screen.findByRole('button', { name: 'Join another line' }))
  expect(await heading('X-ray')).toBeVisible()
})

test.each([
  ['finished', { body: { ...place, status: 'done' } }],
  ['of an ended queue', { body: { ...place, queue_status: 'ended' } }],
  ['unknown', { status: 404 }],
])('a ticket that is %s is forgotten', async (_case, answer) => {
  saveEntry('b1', 'e1')
  fakeServer({ [PAGE]: business(checkup), [TICKET]: answer })
  openPage()
  expect(await nameField()).toBeVisible()
  expect(readSavedEntry('b1')).toBeNull()
})

test('a no-show can join again, and the ticket is kept while staff can still call it', async () => {
  saveEntry('b1', 'e1')
  const out = { ...place, status: 'no_show' }
  fakeServer({ [PAGE]: business(checkup), [TICKET]: { body: out } })
  openPage()
  expect(await nameField()).toBeVisible()
  expect(readSavedEntry('b1')).toBe('e1')
})

test('no connection: the ticket is not forgotten, and the page can try again', async () => {
  saveEntry('b1', 'e1')
  const server = fakeServer({ [PAGE]: 'offline', [TICKET]: 'offline' })
  openPage()
  const retry = await screen.findByRole('button', { name: 'Try again' })
  expect(readSavedEntry('b1')).toBe('e1')

  server.answers[PAGE] = business(checkup, xray)
  await userEvent.click(retry)
  expect(await heading('Clinic')).toBeVisible()
})
