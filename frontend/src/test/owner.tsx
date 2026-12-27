import { render } from '@testing-library/react'
import type { ComponentType } from 'react'
import { createMemoryRouter, RouterProvider } from 'react-router'
import type { Account } from '../api/auth'
import { SessionContext } from '../api/session'

export const owner: Account = {
  id: 'a1',
  business_id: 'b1',
  name: 'Lina',
  email: 'lina@clinic.dz',
  role: 'owner',
}

/** Opens one screen, logged in as the owner. */
export function openAsOwner(Component: ComponentType) {
  const router = createMemoryRouter([{ path: '/', Component }])
  const session = { account: owner, ended: null, signIn: () => {}, signOut: () => {} }
  render(
    <SessionContext value={session}>
      <RouterProvider router={router} />
    </SessionContext>,
  )
}
