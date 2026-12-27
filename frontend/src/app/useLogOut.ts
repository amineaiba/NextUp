import { useState } from 'react'
import { logOut } from '../api/auth'
import { useSession } from '../api/session'

export function useLogOut() {
  const { signOut } = useSession()
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState(false)

  async function leave() {
    if (busy) return
    setBusy(true)
    setFailed(false)
    try {
      await logOut()
      signOut()
    } catch {
      setFailed(true)
      setBusy(false)
    }
  }

  return { busy, failed, leave }
}
