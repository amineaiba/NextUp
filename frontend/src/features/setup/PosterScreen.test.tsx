import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { encode } from 'uqr'
import { expect, test, vi } from 'vitest'
import { openAsOwner } from '../../test/owner'
import { fakeServer } from '../../test/server'
import { isPrivateHost } from './posterAddress'
import { PosterScreen } from './PosterScreen'

test('the poster has the name, the link as text, its QR code and a print button', async () => {
  const print = vi.fn()
  vi.stubGlobal('print', print)
  fakeServer({ 'GET /public/businesses/b1': { body: { name: 'Clinic', services: [] } } })
  openAsOwner(PosterScreen)
  expect(await screen.findByRole('heading', { name: 'Clinic' })).toBeVisible()
  expect(screen.getByText(`${location.host}/b/b1`)).toBeVisible()

  const code = screen.getByRole('img', { name: /QR code/ })
  const drawn = code.querySelector('path')?.getAttribute('d')?.match(/M\d+,\d+/g)
  const { data } = encode(`${location.origin}/b/b1`, { ecc: 'M', boostEcc: true, border: 4 })
  const expected = data.flatMap((row, y) => row.flatMap((dark, x) => (dark ? `M${x},${y}` : [])))
  expect(drawn).toEqual(expected)

  await userEvent.click(screen.getByRole('button', { name: 'Print the poster' }))
  expect(print).toHaveBeenCalledOnce()
})

test('warns when a phone cannot open the address', async () => {
  fakeServer({ 'GET /public/businesses/b1': { body: { name: 'Clinic', services: [] } } })
  openAsOwner(PosterScreen)
  expect(await screen.findByText(/Phones of clients cannot open this code/)).toBeVisible()
})

test.each([
  ['localhost', true],
  ['127.0.0.1', true],
  ['192.168.1.20', true],
  ['172.20.0.3', true],
  ['10.0.0.5', true],
  ['[::1]', true],
  ['[fd12::1]', true],
  ['laptop.local', true],
  ['172.32.0.3', false],
  ['nextup.dz', false],
  ['10.example.com', false],
  ['[2001:db8::1]', false],
])('%s private: %s', (hostname, expected) => {
  expect(isPrivateHost(hostname)).toBe(expected)
})
