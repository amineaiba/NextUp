import { useState } from 'react'
import { useNavigate } from 'react-router'
import { joinQueue } from '../../api/entries'
import { saveEntry } from '../../api/savedEntry'

/** Join a queue, remember the entry on this phone, and go to the ticket. */
export function useJoin(businessId: string) {
  const navigate = useNavigate()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<unknown>(null)

  async function join(queueId: string, name: string) {
    if (busy) return
    setBusy(true)
    setError(null)
    try {
      const entry = await joinQueue(queueId, name)
      saveEntry(businessId, entry.id)
      // Still busy until the ticket replaces this screen.
      await navigate(`/t/${entry.id}`)
    } catch (failure) {
      setError(failure)
      setBusy(false)
    }
  }

  return { busy, error, join }
}
