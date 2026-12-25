import { useState } from 'react'
import { createInvite } from '../../api/staff'
import { describeProblem } from './words'

/** Makes invite links. The server never shows a link again, so it lives only here. */
export function useInvite() {
  const [link, setLink] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)

  async function create() {
    if (busy) return
    setBusy(true)
    setProblem(null)
    try {
      const { token } = await createInvite()
      setLink(`${location.origin}/invite#${token}`)
    } catch (error) {
      setProblem(describeProblem(error))
    } finally {
      setBusy(false)
    }
  }

  return { link, busy, problem, create }
}
