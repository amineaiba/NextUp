import { useState } from 'react'
import { ApiError } from '../../api/client'
import { removeStaff } from '../../api/staff'
import { describeProblem } from './words'

export function useRemove(accountId: string, onRemoved: () => void) {
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)

  async function remove() {
    if (busy) return
    setBusy(true)
    setProblem(null)
    try {
      await removeStaff(accountId)
      onRemoved()
    } catch (error) {
      // Removed before, for example in another tab.
      if (error instanceof ApiError && error.status === 404) onRemoved()
      else setProblem(describeProblem(error))
    } finally {
      setBusy(false)
    }
  }

  return { busy, problem, remove, clearProblem: () => setProblem(null) }
}
