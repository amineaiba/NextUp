import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'
import { openAsOwner } from '../../test/owner'
import { fakeServer } from '../../test/server'
import { SetupScreen } from './SetupScreen'

const SERVICES = 'GET /services'
const COUNTERS = 'GET /services/s1/counters'
const ADD_SERVICE = 'POST /services'
const ADD_COUNTER = 'POST /services/s1/counters'
const CHANGE_COUNTER = 'PATCH /counters/c1'

const service = { id: 's1', name: 'Consultation' }
const counter = { id: 'c1', label: 'Counter 1', is_active: true, held_by: null }
const ready = { [SERVICES]: { body: [service] }, [COUNTERS]: { body: [counter] } }

const button = (name: string) => screen.getByRole('button', { name })
const press = (name: string) => userEvent.click(button(name))
const field = (name: string) => screen.getByLabelText(name)

test('a new owner is led: service, counter, then the poster and the line', async () => {
  const server = fakeServer({ [SERVICES]: { body: [] } })
  openAsOwner(SetupScreen)
  expect(await screen.findByRole('heading', { name: 'Add your first service' })).toBeVisible()
  expect(screen.queryByRole('link', { name: 'Print the poster' })).not.toBeInTheDocument()

  server.answers[ADD_SERVICE] = { status: 201, body: service }
  server.answers[SERVICES] = { body: [service] }
  server.answers[COUNTERS] = { body: [] }
  await userEvent.type(field('Name of the service'), ' Consultation ')
  await userEvent.dblClick(button('Add the service'))
  expect(await screen.findByRole('heading', { name: 'Add your first counter' })).toBeVisible()
  expect(server.count(ADD_SERVICE)).toBe(1)
  expect(server.bodyOf(ADD_SERVICE)).toEqual({ name: 'Consultation' })
  expect(screen.getByRole('heading', { name: 'Setup' })).toHaveFocus()

  server.answers[ADD_COUNTER] = { status: 201, body: counter }
  server.answers[COUNTERS] = { body: [counter] }
  await userEvent.type(field('Name of the counter'), 'Counter 1{Enter}')
  expect(await screen.findByRole('link', { name: 'Print the poster' })).toHaveAttribute(
    'href',
    '/setup/poster',
  )
  expect(screen.getByRole('link', { name: 'Go to the line' })).toHaveAttribute('href', '/work')
  const display = screen.getByRole('link', { name: /TV display/ })
  expect(display).toHaveAttribute('href', '/tv/b1')
  expect(display).toHaveAttribute('target', '_blank')
})

test('each naming mistake is told at the field, and nothing is sent', async () => {
  const server = fakeServer({ ...ready })
  openAsOwner(SetupScreen)
  await screen.findByRole('heading', { name: 'Counter 1' })
  await press('Add a counter to Consultation')
  const name = field('Name of the new counter')
  expect(name).toHaveFocus()

  await press('Add')
  expect(name).toHaveAccessibleDescription(/Write a name/)
  await userEvent.type(name, ' counter 1')
  await press('Add')
  expect(name).toHaveAccessibleDescription(/already have a counter with this name/)
  await userEvent.clear(name)
  await userEvent.type(name, 'é'.repeat(81))
  await press('Add')
  expect(name).toHaveAccessibleDescription(/too long/)
  expect(server.count(ADD_COUNTER)).toBe(0)

  await userEvent.clear(name)
  await userEvent.type(name, 'Counter 2')
  server.answers[ADD_COUNTER] = 'offline'
  await press('Add')
  await waitFor(() => expect(name).toHaveAccessibleDescription(/No connection/))
  expect(name).toHaveValue('Counter 2')
})

test('a rename shows at once, even when the next answer does not come', async () => {
  const server = fakeServer({ ...ready })
  openAsOwner(SetupScreen)
  await screen.findByRole('heading', { name: 'Consultation' })
  await press('Rename Consultation')
  const name = field('Name of the service')
  expect(name).toHaveValue('Consultation')

  server.answers['PATCH /services/s1'] = { body: { ...service, name: 'Checkup' } }
  server.answers[SERVICES] = 'offline'
  await userEvent.clear(name)
  await userEvent.type(name, 'Checkup{Enter}')
  expect(await screen.findByRole('heading', { name: 'Checkup' })).toBeVisible()
  expect(button('Rename Checkup')).toHaveFocus()
  expect(await screen.findByText(/Not updated since/)).toBeVisible()
  expect(screen.getByRole('heading', { name: 'Checkup' })).toBeVisible()
})

test('a free counter turns off and on without a question', async () => {
  const server = fakeServer({ ...ready })
  openAsOwner(SetupScreen)
  await screen.findByRole('heading', { name: 'Counter 1' })

  const off = { ...counter, is_active: false }
  server.answers[CHANGE_COUNTER] = { body: off }
  server.answers[COUNTERS] = { body: [off] }
  await press('Turn off Counter 1')
  expect(await screen.findByText('Turned off')).toBeVisible()
  expect(server.bodyOf(CHANGE_COUNTER)).toEqual({ is_active: false })

  server.answers[CHANGE_COUNTER] = { body: counter }
  server.answers[COUNTERS] = { body: [counter] }
  await press('Turn on Counter 1')
  expect(await screen.findByRole('button', { name: 'Turn off Counter 1' })).toBeVisible()
})

test('a counter somebody works at asks first', async () => {
  const held = { ...counter, held_by: { id: 'a2', name: 'Karim' } }
  const server = fakeServer({ ...ready, [COUNTERS]: { body: [held] } })
  openAsOwner(SetupScreen)
  await screen.findByText('Used by Karim')
  await press('Turn off Counter 1')
  const question = within(screen.getByRole('dialog'))
  expect(question.getByText(/Finish with the client there first/)).toBeVisible()
  expect(server.count(CHANGE_COUNTER)).toBe(0)

  server.answers[CHANGE_COUNTER] = 'offline'
  await userEvent.click(question.getByRole('button', { name: 'Turn it off' }))
  expect(await question.findByRole('alert')).toHaveTextContent(/No connection/)
  await userEvent.click(question.getByRole('button', { name: 'Keep it on' }))
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
})

const pollNow = () => act(async () => document.dispatchEvent(new Event('visibilitychange')))

function later() {
  let answer = (_: { body: unknown }) => {}
  const promise = new Promise<{ body: unknown }>((resolve) => {
    answer = resolve
  })
  return { promise, answer: (body: unknown) => act(async () => answer({ body })) }
}

const lab = { ...counter, id: 'c2', label: 'Laboratory' }

async function sendLaboratory(server: ReturnType<typeof fakeServer>) {
  const save = later()
  server.answers[ADD_COUNTER] = save.promise
  await screen.findByRole('heading', { name: 'Counter 1' })
  await press('Add a counter to Consultation')
  await userEvent.type(field('Name of the new counter'), 'Laboratory{Enter}')
  return save
}

test.each([
  ['without the new counter', [counter]],
  ['with the new counter', [counter, lab]],
])('a poll that answers during a save, %s: it shows once', async (_case, polled) => {
  const server = fakeServer({ ...ready })
  openAsOwner(SetupScreen)
  const save = await sendLaboratory(server)
  server.answers[COUNTERS] = { body: polled }
  await pollNow()
  expect(server.count(COUNTERS)).toBe(2)

  // The next answer never helps: only the saved change can show it.
  server.answers[SERVICES] = 'offline'
  await save.answer(lab)
  expect(screen.getAllByRole('heading', { name: 'Laboratory' })).toHaveLength(1)
  expect(screen.queryByLabelText('Name of the new counter')).not.toBeInTheDocument()
})

test('a poll from before a save that answers after it does not hide the change', async () => {
  const server = fakeServer({ ...ready })
  openAsOwner(SetupScreen)
  const save = await sendLaboratory(server)
  const poll = later()
  server.answers[COUNTERS] = poll.promise
  await pollNow()
  await save.answer(lab)
  expect(screen.getByRole('heading', { name: 'Laboratory' })).toBeVisible()

  server.answers[SERVICES] = 'offline'
  await poll.answer([counter])
  expect(await screen.findByText(/Not updated since/)).toBeVisible()
  expect(screen.getByRole('heading', { name: 'Laboratory' })).toBeVisible()
})
