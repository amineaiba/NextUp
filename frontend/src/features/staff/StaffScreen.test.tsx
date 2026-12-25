import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { openAsOwner, owner } from '../../test/owner'
import { fakeServer } from '../../test/server'
import { StaffScreen } from './StaffScreen'

const LIST = 'GET /staff'
const REMOVE = 'DELETE /staff/a2'
const INVITE = 'POST /staff/invites'
const karim = { ...owner, id: 'a2', name: 'Karim', email: 'karim@clinic.dz', role: 'staff' }
const link = () => `${location.origin}/invite#secret`

function withNavigator(extra: object) {
  vi.stubGlobal('navigator', Object.assign(Object.create(navigator), extra))
}

test('the owner is in the list and cannot be removed there', async () => {
  fakeServer({ [LIST]: { body: [karim] } })
  openAsOwner(StaffScreen)
  expect(await screen.findByText('karim@clinic.dz')).toBeVisible()
  expect(screen.getByText('lina@clinic.dz')).toBeVisible()
  expect(screen.getAllByRole('button', { name: /^Remove/ })).toHaveLength(1)
})

test('removing asks first, says when it fails, then takes the person off the list', async () => {
  const server = fakeServer({ [LIST]: { body: [karim] }, [REMOVE]: 'offline' })
  openAsOwner(StaffScreen)
  await userEvent.click(await screen.findByRole('button', { name: 'Remove Karim' }))
  const question = within(screen.getByRole('dialog', { name: 'Remove Karim?' }))
  expect(server.count(REMOVE)).toBe(0)

  const remove = question.getByRole('button', { name: 'Remove from staff' })
  await userEvent.click(remove)
  expect(await question.findByRole('alert')).toHaveTextContent(/No connection/)

  server.answers[REMOVE] = {}
  server.answers[LIST] = { body: [] }
  await userEvent.click(remove)
  await waitFor(() => expect(screen.queryByText('karim@clinic.dz')).not.toBeInTheDocument())
  expect(screen.getByRole('status')).toHaveTextContent('Karim was removed.')
  expect(screen.getByRole('heading', { name: 'Staff' })).toHaveFocus()
  expect(screen.getByText(/Only you can call clients now/)).toBeVisible()
})

test('an invite link can be copied, and says how long it works', async () => {
  const writeText = vi.fn().mockResolvedValue(undefined)
  withNavigator({ clipboard: { writeText }, share: undefined })
  let answer = (_: { body: unknown }) => {}
  const invite = new Promise<{ body: unknown }>((resolve) => {
    answer = resolve
  })
  const server = fakeServer({ [LIST]: { body: [] }, [INVITE]: invite })
  openAsOwner(StaffScreen)
  expect(await screen.findByText(/works once and for 7 days/)).toBeVisible()
  await userEvent.dblClick(screen.getByRole('button', { name: 'Create an invite link' }))
  answer({ body: { token: 'secret' } })
  expect(await screen.findByText(link())).toBeVisible()
  expect(server.count(INVITE)).toBe(1)
  expect(screen.queryByRole('button', { name: 'Share the link' })).not.toBeInTheDocument()

  // Not userEvent: it puts its own clipboard in place.
  screen.getByRole('button', { name: 'Copy the link' }).click()
  expect(await screen.findByText('The link is copied.')).toBeVisible()
  expect(writeText).toHaveBeenCalledWith(link())
})

test('a phone shares the link, and closing the share menu is not an error', async () => {
  const share = vi.fn().mockRejectedValue(new DOMException('closed', 'AbortError'))
  withNavigator({ clipboard: undefined, share })
  fakeServer({ [LIST]: { body: [] }, [INVITE]: { body: { token: 'secret' } } })
  openAsOwner(StaffScreen)
  await userEvent.click(await screen.findByRole('button', { name: 'Create an invite link' }))
  ;(await screen.findByRole('button', { name: 'Share the link' })).click()
  await waitFor(() => expect(share).toHaveBeenCalledWith(expect.objectContaining({ url: link() })))
  expect(screen.queryByText(/did not work/)).not.toBeInTheDocument()

  screen.getByRole('button', { name: 'Copy the link' }).click()
  expect(await screen.findByText(/Select the link and copy it yourself/)).toBeVisible()
})
