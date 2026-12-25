import { useState } from 'react'
import { describeSaveError } from './words'

/** Turns a counter on or off. `turn` tells if it worked. */
export function useTurn(send: (on: boolean) => Promise<void>) {
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)

  async function turn(on: boolean): Promise<boolean> {
    if (busy) return false
    setBusy(true)
    setProblem(null)
    try {
      await send(on)
      return true
    } catch (error) {
      setProblem(describeSaveError(error))
      return false
    } finally {
      setBusy(false)
    }
  }

  return { busy, problem, turn }
}
