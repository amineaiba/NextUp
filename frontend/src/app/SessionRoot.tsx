import { useEffect, useEffectEvent, useState } from 'react'
import { Outlet } from 'react-router'
import { type Account, getMe } from '../api/auth'
import { ApiError, onNotLoggedIn } from '../api/client'
import { SessionContext, type SessionState } from '../api/session'
import { usePolling } from '../api/usePolling'
import { LoadingPage, LoadProblemPage } from '../ui/MessagePage'

async function findSession(): Promise<SessionState> {
  try {
    return { account: await getMe(), ended: null }
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return { account: null, ended: null }
    throw error
  }
}

/** Asks once who is logged in, then follows log in, log out and a session that dies. */
export function SessionRoot() {
  const first = usePolling('session', findSession, { isFinal: ({ data }) => data !== null })
  const [change, setChange] = useState<SessionState | null>(null)
  const session = change ?? first.data

  const loseSession = useEffectEvent(() => {
    if (session?.account) setChange({ account: null, ended: 'lost' })
  })
  useEffect(() => onNotLoggedIn(() => loseSession()), [])

  if (!session) return first.error ? <LoadProblemPage onRetry={first.refresh} /> : <LoadingPage />

  const signIn = (account: Account) => setChange({ account, ended: null })
  const signOut = () => setChange({ account: null, ended: 'logout' })
  return (
    <SessionContext value={{ ...session, signIn, signOut }}>
      <Outlet />
    </SessionContext>
  )
}
