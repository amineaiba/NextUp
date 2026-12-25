import type { Account } from './auth'
import { request } from './client'

/** The people who joined by an invite. The owner is not in it. */
export function listStaff(): Promise<Account[]> {
  return request('/staff')
}

export function removeStaff(accountId: string): Promise<void> {
  return request(`/staff/${accountId}`, { method: 'DELETE' })
}

export function createInvite(): Promise<{ token: string }> {
  return request('/staff/invites', { method: 'POST' })
}
