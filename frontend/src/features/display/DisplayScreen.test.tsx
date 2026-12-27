import { act, render, screen, within } from '@testing-library/react'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { afterEach, expect, test, vi } from 'vitest'
import type { DisplayCall, DisplayQueue } from '../../api/display'
import { fakeServer } from '../../test/server'
import { DisplayScreen } from './DisplayScreen'

const DISPLAY = 'GET /public/businesses/b1/display'

const call = (ticket_number: number, counter_label: string, minute: number): DisplayCall => ({
  ticket_number,
  counter_label,
  called_at: `2026-01-05T09:${String(minute).padStart(2, '0')}:00Z`,
})

const queue = (id: string, service_name: string, called: DisplayCall[]): DisplayQueue => ({
  id,
  service_name,
  waiting: 4,
  called,
})

const answer = (...queues: DisplayQueue[]) => ({ body: { name: 'Test Clinic', queues } })

function openDisplay() {
  const router = createMemoryRouter([{ path: '/tv/:businessId', Component: DisplayScreen }], {
    initialEntries: ['/tv/b1'],
  })
  render(<RouterProvider router={router} />)
}

const pollNow = () => act(async () => document.dispatchEvent(new Event('visibilitychange')))
const numbersIn = (service: HTMLElement) =>
  within(service)
    .getAllByRole('listitem')
    .map((item) => item.textContent)

afterEach(() => {
  Reflect.deleteProperty(navigator, 'wakeLock')
})

test('keeps two services apart, also with the same name and number', async () => {
  fakeServer({
    [DISPLAY]: answer(
      queue('q1', 'Checkup', [call(5, 'Room 1', 2)]),
      queue('q2', 'Checkup', [call(5, 'Room 9', 1)]),
    ),
  })
  openDisplay()
  const [first, second] = await screen.findAllByRole('region', { name: 'Checkup' })
  expect(numbersIn(first!)).toEqual(['5 Room 1'])
  expect(numbersIn(second!)).toEqual(['5 Room 9'])
})

test('a new call comes on top and is read out, and only it rises', async () => {
  const server = fakeServer({ [DISPLAY]: answer(queue('q1', 'Checkup', [call(5, 'Room 1', 1)])) })
  openDisplay()
  const service = await screen.findByRole('region', { name: 'Checkup' })
  expect(service.querySelector('.display-rise')).toBeNull()

  server.answers[DISPLAY] = answer(
    queue('q1', 'Checkup', [call(6, 'Room 2', 2), call(5, 'Room 1', 1)]),
  )
  await pollNow()
  expect(numbersIn(service)).toEqual(['6 Room 2', '5 Room 1'])
  expect(service.querySelectorAll('.display-rise')).toHaveLength(1)
  expect(service.querySelector('.display-rise')).toHaveTextContent('6 Room 2')
  expect(screen.getByRole('status')).toHaveTextContent('Number 6, Checkup, go to Room 2')
})

test('says how many older numbers do not fit', async () => {
  const called = [7, 6, 5, 4, 3, 2, 1].map((n) => call(n, `Room ${n}`, n))
  fakeServer({ [DISPLAY]: answer(queue('q1', 'Checkup', called)) })
  openDisplay()
  const service = await screen.findByRole('region', { name: 'Checkup' })
  expect(numbersIn(service)).toHaveLength(5)
  expect(numbersIn(service)[0]).toBe('7 Room 7')
  expect(screen.getByText('2 older numbers are not shown')).toBeVisible()
})

test('nobody called, and no line open, each have their own words', async () => {
  const server = fakeServer({ [DISPLAY]: answer(queue('q1', 'Checkup', [])) })
  openDisplay()
  expect(await screen.findByText('Nobody is called right now')).toBeVisible()
  expect(screen.getByText('4 waiting')).toBeVisible()

  server.answers[DISPLAY] = answer()
  await pollNow()
  expect(screen.getByText('No line is open right now')).toBeVisible()
})

test('keeps the last numbers through any failure, then recovers by itself', async () => {
  vi.useFakeTimers()
  const pass = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))
  const server = fakeServer({ [DISPLAY]: answer(queue('q1', 'Checkup', [call(5, 'Room 1', 1)])) })
  openDisplay()
  await pass(0)

  for (const failure of ['offline', { status: 404 }] as const) {
    server.answers[DISPLAY] = failure
    await pass(5000)
    expect(screen.getByText('5')).toBeVisible()
    expect(screen.getByText(/Not updated since/)).toBeVisible()
  }

  server.answers[DISPLAY] = answer(queue('q1', 'Checkup', [call(6, 'Room 1', 2)]))
  await pass(5000)
  expect(screen.getByText('6')).toBeVisible()
  expect(screen.queryByText(/Not updated since/)).not.toBeInTheDocument()
})

test('an unknown business has a clear page', async () => {
  fakeServer({ [DISPLAY]: { status: 404 } })
  openDisplay()
  expect(await screen.findByRole('heading', { name: 'We cannot find this business' })).toBeVisible()
})

test('keeps the screen on, and asks again when the page is back', async () => {
  const requestLock = vi.fn().mockResolvedValue({ release: vi.fn() })
  Object.defineProperty(navigator, 'wakeLock', {
    value: { request: requestLock },
    configurable: true,
  })
  fakeServer({ [DISPLAY]: answer() })
  openDisplay()
  await screen.findByText('No line is open right now')
  expect(requestLock).toHaveBeenCalledTimes(1)
  await pollNow()
  expect(requestLock).toHaveBeenCalledTimes(2)
})
