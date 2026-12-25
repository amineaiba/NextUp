import { request } from './client'

export interface Account {
  id: string
  business_id: string
  name: string
  email: string
  role: 'owner' | 'staff'
}

interface NewAccount {
  name: string
  email: string
  password: string
}

export function getMe(): Promise<Account> {
  return request('/auth/me')
}

export function logIn(body: { email: string; password: string }): Promise<Account> {
  return request('/auth/login', { method: 'POST', body })
}

export function signUp(body: NewAccount & { business_name: string }): Promise<Account> {
  return request('/auth/signup', { method: 'POST', body })
}

export function acceptInvite(body: NewAccount & { token: string }): Promise<Account> {
  return request('/staff/invites/accept', { method: 'POST', body })
}

export function logOut(): Promise<void> {
  return request('/auth/logout', { method: 'POST' })
}
