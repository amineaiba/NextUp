import { act, render, screen } from '@testing-library/react'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { expect, test } from 'vitest'
import { fakeServer } from '../../test/server'
import { TicketScreen } from './TicketScreen'

const TICKET = 'GET /public/entries/e1'
const place = {
  id: 'e1',
  ticket_number: 128,
  status: 'waiting',
  queue_status: 'open',
  people_ahead: 3,
  service_name: 'Checkup',
  counter_label: null,
}

function openTicket() {
  const router = createMemoryRouter([{ path: '/t/:entryId', Component: TicketScreen }], {
    initialEntries: ['/t/e1'],
  })
  render(<RouterProvider router={router} />)
}

const pollNow = () => act(async () => document.dispatchEvent(new Event('visibilitychange')))

test('shows the number and the people ahead, and keeps them when the connection drops', async () => {
  const server = fakeServer({ [TICKET]: { body: place } })
  openTicket()
  expect(await screen.findByRole('heading', { name: 'Your ticket number is 128' })).toBeVisible()
  expect(screen.getByRole('status')).toHaveTextContent('3 people ahead of you')

  server.answers[TICKET] = 'offline'
  await pollNow()
  expect(await screen.findByText(/Not updated since/)).toBeVisible()
  expect(screen.getByRole('status')).toHaveTextContent('3 people ahead of you')

  server.answers[TICKET] = { body: { ...place, status: 'called', counter_label: 'Counter A' } }
  await pollNow()
  expect(await screen.findByText('Your turn, go to Counter A')).toBeVisible()
  expect(screen.queryByText(/Not updated since/)).not.toBeInTheDocument()
})

test('an unknown ticket has a clear page', async () => {
  fakeServer({ [TICKET]: { status: 404 } })
  openTicket()
  expect(await screen.findByRole('heading', { name: 'We cannot find this ticket' })).toBeVisible()
})
