import { useEffect, useState } from 'react'
import { isUnknown } from '../../api/client'
import { getPlace, isActive, isFinished } from '../../api/entries'
import { forgetEntry, readSavedEntry } from '../../api/savedEntry'
import { usePolling } from '../../api/usePolling'

/** The ticket this phone already has at this business, if it still counts. */
export function useSavedTicket(businessId: string) {
  const [entryId] = useState(() => readSavedEntry(businessId))
  const { data, error } = usePolling(entryId, () => getPlace(entryId!), {
    // One real answer is enough. Without a connection, keep trying.
    isFinal: (answer) => answer.data !== null || isUnknown(answer.error),
  })

  const isOver = data ? isFinished(data) : isUnknown(error)
  useEffect(() => {
    if (isOver && entryId) forgetEntry(businessId, entryId)
  }, [isOver, businessId, entryId])

  return {
    checking: entryId !== null && data === null && error === null,
    ticket: data && isActive(data) ? data : null,
  }
}
