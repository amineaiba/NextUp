import { useState } from 'react'
import { usePolling } from './usePolling'

interface Edit<T> {
  /** The answer this edit was made on. A newer answer already has it. */
  since: number | null
  change: (data: T) => T
}

/** Polling for a list this person also changes: a saved change shows before the next answer. */
export function useEditablePolling<T>(key: string, load: () => Promise<T>) {
  const { data, error, updatedAt, refresh } = usePolling(key, load)
  const [edits, setEdits] = useState<Edit<T>[]>([])

  /** Call it after the server said yes. */
  function edit(change: (data: T) => T) {
    setEdits((last) => [
      ...last.filter(({ since }) => since === updatedAt),
      { since: updatedAt, change },
    ])
    refresh()
  }

  let shown = data
  for (const { since, change } of edits) {
    if (shown !== null && since === updatedAt) shown = change(shown)
  }
  return { data: shown, error, updatedAt, refresh, edit }
}
