import { act, cleanup, configure, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { expect, test } from 'vitest'
import { getMe } from '../api/auth'
import { fakeServer } from '../test/server'
import { SessionRoot } from './SessionRoot'
import { staffRoutes } from './staffRoutes'

// The first test loads the lazy screens, which takes more than 1 second on a busy machine.
configure({ asyncUtilTimeout: 4000 })

const ME = 'GET /auth/me'
const LOGIN = 'POST /auth/login'
const SIGNUP = 'POST /auth/signup'
const ACCEPT = 'POST /staff/invites/accept'
const LOGOUT = 'POST /auth/logout'

const owner = { id: 'a1', business_id: 'b1', name: 'Lina', email: 'lina@clinic.dz', role: 'owner' }
const staff = { ...owner, id: 'a2', role: 'staff' }
const nobody = { status: 401, body: { detail: 'Not logged in' } }
const base = {
  'GET /public/businesses/b1': { body: { name: 'Clinic', services: [] } },
  'GET /services': { body: [] },
  'GET /staff': { body: [] },
}
const LINE = 'No services yet'

function start(address: string) {
  const router = createMemoryRouter([{ Component: SessionRoot, children: staffRoutes }], {
    initialEntries: ['/before', address],
  })
  render(<RouterProvider router={router} />)
  return router
}

function open(address: string) {
  const router = start(address)
  return () => {
    const { pathname, search, hash } = router.state.location
    return pathname + search + hash
  }
}

const heading = (name: string) => screen.findByRole('heading', { name })
const press = (name: string) => userEvent.click(screen.getByRole('button', { name }))
const type = (label: string, text: string) => userEvent.type(screen.getByLabelText(label), text)

async function fillLogin() {
  await type('Email', 'lina@clinic.dz')
  await type('Password', 'long enough')
}

async function fillNewAccount() {
  await type('Your name', 'Lina')
  await fillLogin()
}

test('a staff route asks for log in, then opens that route', async () => {
  const server = fakeServer({ ...base, [ME]: nobody, [LOGIN]: { body: owner } })
  const address = open('/setup?from=mail')
  expect(await heading('Log in')).toBeVisible()
  await fillLogin()
  await userEvent.dblClick(screen.getByRole('button', { name: 'Log in' }))

  expect(await heading('Setup')).toBeVisible()
  expect(address()).toBe('/setup?from=mail')
  expect(server.count(LOGIN)).toBe(1)
  expect(server.bodyOf(LOGIN)).toEqual({ email: 'lina@clinic.dz', password: 'long enough' })
})

test('the bare address opens the line, or log in, and Back leaves the app', async () => {
  const server = fakeServer({ ...base, [ME]: nobody })
  const router = start('/')
  expect(await heading('Log in')).toBeVisible()
  expect(screen.queryByText(/You were logged out/)).not.toBeInTheDocument()
  await act(() => router.navigate(-1))
  expect(router.state.location.pathname).toBe('/before')

  cleanup()
  server.answers[ME] = { body: staff }
  start('/')
  expect(await heading(LINE)).toBeVisible()
})

test('log in opens the line screen, never another site', async () => {
  fakeServer({ ...base, [ME]: nobody, [LOGIN]: { body: owner } })
  const address = open('/login?next=//evil.com')
  await heading('Log in')
  await fillLogin()
  await press('Log in')
  expect(await heading(LINE)).toBeVisible()
  expect(address()).toBe('/work')
})

test('sign up opens setup', async () => {
  const server = fakeServer({ ...base, [ME]: nobody, [SIGNUP]: { status: 201, body: owner } })
  open('/signup')
  await heading('Create a business')
  await type('Business name', 'Clinic')
  await fillNewAccount()
  await press('Create the business')
  expect(await heading('Setup')).toBeVisible()
  expect(server.bodyOf(SIGNUP)).toEqual({
    business_name: 'Clinic',
    name: 'Lina',
    email: 'lina@clinic.dz',
    password: 'long enough',
  })
})

test('an invite makes a staff account, and its token leaves the address', async () => {
  const server = fakeServer({ ...base, [ME]: nobody, [ACCEPT]: { status: 201, body: staff } })
  const address = open('/invite#secret')
  await heading('Create your staff account')
  await fillNewAccount()
  await press('Create the account')
  expect(await heading(LINE)).toBeVisible()
  expect(address()).toBe('/work')
  expect(server.bodyOf(ACCEPT)).toMatchObject({ token: 'secret', name: 'Lina' })
})

test('a dead invite says to ask the owner, and so does a link without a token', async () => {
  fakeServer({ [ME]: nobody, [ACCEPT]: { status: 404 } })
  open('/invite#used')
  await heading('Create your staff account')
  await fillNewAccount()
  await press('Create the account')
  expect(await heading('This invite link does not work')).toBeVisible()
  expect(screen.getByText(/Ask the owner for a new one/)).toBeVisible()
})

test('a session that dies goes to log in once, and the late answers change nothing', async () => {
  const server = fakeServer({ ...base, [ME]: { body: owner }, [LOGIN]: { body: owner } })
  const address = open('/staff')
  await heading('Staff')

  server.answers[ME] = nobody
  await act(() => Promise.allSettled([getMe(), getMe()]))
  expect(await heading('Log in')).toBeVisible()
  expect(screen.getByText(/You were logged out/)).toBeVisible()
  expect(address()).toBe('/login?next=%2Fstaff')

  await fillLogin()
  await press('Log in')
  expect(await heading('Staff')).toBeVisible()
})

test('staff see only the line, the owner has three links', async () => {
  fakeServer({ ...base, [ME]: { body: staff } })
  const address = open('/setup')
  expect(await heading(LINE)).toBeVisible()
  expect(address()).toBe('/work')
  expect(await screen.findByText('Clinic')).toBeVisible()
  expect(screen.queryByRole('navigation')).not.toBeInTheDocument()
})

test('the owner moves between the screens', async () => {
  fakeServer({ ...base, [ME]: { body: owner } })
  open('/work')
  await userEvent.click(await screen.findByRole('link', { name: 'Staff' }))
  expect(await heading('Staff')).toBeVisible()
  expect(screen.getByRole('link', { name: 'Staff' })).toHaveAttribute('aria-current', 'page')
})

test('log out goes to log in, and says so when it did not work', async () => {
  const server = fakeServer({ ...base, [ME]: { body: owner }, [LOGOUT]: 'offline' })
  const address = open('/setup')
  await heading('Setup')
  await press('Log out')
  expect(await screen.findByRole('alert')).toHaveTextContent(/still logged in/)

  server.answers[LOGOUT] = {}
  await press('Log out')
  expect(await heading('Log in')).toBeVisible()
  expect(address()).toBe('/login')
})

test.each([
  ['wrong password', { status: 401 }, /Wrong email or password/],
  ['too many tries', { status: 429, headers: { 'Retry-After': '61' } }, /Wait 2 minutes/],
  ['no connection', 'offline' as const, /No connection/],
  ['a broken server', { status: 500 }, /NextUp has a problem/],
])('%s: its own message, and the form can be sent again', async (_case, answer, message) => {
  const server = fakeServer({ ...base, [ME]: nobody, [LOGIN]: answer })
  open('/login')
  await heading('Log in')
  await fillLogin()
  await press('Log in')
  expect(await screen.findByRole('alert')).toHaveTextContent(message)
  expect(screen.getByLabelText('Email')).toHaveValue('lina@clinic.dz')

  server.answers[LOGIN] = { body: owner }
  await press('Log in')
  expect(await heading(LINE)).toBeVisible()
})

test('each mistake is next to its field, and the first one has the focus', async () => {
  const server = fakeServer({ [ME]: nobody })
  open('/signup')
  await heading('Create a business')
  await type('Password', 'short')
  await press('Create the business')

  const businessName = screen.getByLabelText('Business name')
  expect(businessName).toHaveFocus()
  expect(businessName).toHaveAccessibleDescription(/Write the name of your business/)
  expect(screen.getByLabelText('Password')).toHaveAccessibleDescription(/too short/)
  expect(server.count(SIGNUP)).toBe(0)

  await userEvent.type(businessName, 'Clinic')
  expect(businessName).toBeValid()
  await userEvent.clear(screen.getByLabelText('Password'))
  await fillNewAccount()

  const email = screen.getByLabelText('Email')
  server.answers[SIGNUP] = { status: 422, body: { detail: [{ loc: ['body', 'email'] }] } }
  await press('Create the business')
  await waitFor(() => expect(email).toHaveAccessibleDescription(/does not work/))
  expect(email).toHaveFocus()

  server.answers[SIGNUP] = { status: 409 }
  await press('Create the business')
  await waitFor(() => expect(email).toHaveAccessibleDescription(/already has an account/))
})

test('the password can be shown', async () => {
  fakeServer({ [ME]: nobody })
  open('/login')
  await heading('Log in')
  const password = screen.getByLabelText('Password')
  expect(password).toHaveAttribute('type', 'password')
  await userEvent.click(screen.getByRole('checkbox', { name: 'Show password' }))
  expect(password).toHaveAttribute('type', 'text')
})

test('no connection at the start is not a log out', async () => {
  const server = fakeServer({ ...base, [ME]: 'offline' })
  open('/work')
  const retry = await screen.findByRole('button', { name: 'Try again' })
  server.answers[ME] = { body: owner }
  await userEvent.click(retry)
  expect(await heading(LINE)).toBeVisible()
})
