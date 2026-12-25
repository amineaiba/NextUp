import { useState } from 'react'
import { ApiError } from '../../api/client'
import { holdCounter } from '../../api/counters'
import type { Counter } from '../../api/services'
import { describeProblem } from './words'

interface HoldOutcome {
  onHeld: (counter: Counter) => void
  /** Another person changed the counters first. */
  onRefused: () => void
}

export function useHold({ onHeld, onRefused }: HoldOutcome) {
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)

  async function hold(counter: Counter, takeOver: boolean) {
    if (busy) return
    setBusy(true)
    setProblem(null)
    try {
      onHeld(await holdCounter(counter.id, takeOver))
    } catch (error) {
      onRefused()
      const isRefusal = error instanceof ApiError && error.status === 409
      setProblem(
        isRefusal
          ? `${counter.label} was just taken or turned off. Choose again.`
          : describeProblem(error),
      )
    } finally {
      setBusy(false)
    }
  }

  return { busy, problem, hold }
}
