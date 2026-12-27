import { useState } from 'react'
import { ApiError, ConnectionError } from '../../api/client'
import { leaveQueue } from '../../api/entries'

interface LeaveOutcome {
  onLeft: () => void
  /** The entry was finished before this request, so there was nothing to leave. */
  onAlreadyOver: () => void
}

export function useLeave(entryId: string, { onLeft, onAlreadyOver }: LeaveOutcome) {
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)

  async function leave() {
    if (busy) return
    setBusy(true)
    setProblem(null)
    try {
      await leaveQueue(entryId)
      onLeft()
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) onAlreadyOver()
      else setProblem(describeProblem(error))
    } finally {
      setBusy(false)
    }
  }

  return { busy, problem, leave, clearProblem: () => setProblem(null) }
}

function describeProblem(error: unknown): string {
  return error instanceof ConnectionError
    ? 'No connection. Check your internet, then try again.'
    : 'This did not work. Wait a moment, then try again.'
}
