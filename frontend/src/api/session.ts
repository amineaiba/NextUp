import { createContext, useContext } from 'react'
import type { Account } from './auth'

export interface SessionState {
  account: Account | null
  /** Why there is no account any more: the person logged out, or the server ended it. */
  ended: 'logout' | 'lost' | null
}

export interface Session extends SessionState {
  signIn: (account: Account) => void
  signOut: () => void
}

export const SessionContext = createContext<Session | null>(null)

export function useSession(): Session {
  const session = useContext(SessionContext)
  if (!session) throw new Error('This screen is outside SessionRoot')
  return session
}

/** Who is logged in. Only for screens inside the staff shell. */
export function useAccount(): Account {
  const { account } = useSession()
  if (!account) throw new Error('This screen is outside StaffShell')
  return account
}
