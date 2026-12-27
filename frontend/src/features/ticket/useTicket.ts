import { useEffect, useState } from 'react'
import { isUnknown } from '../../api/client'
import { getPlace, isFinished } from '../../api/entries'
import { forgetEntry } from '../../api/savedEntry'
import { usePolling } from '../../api/usePolling'
import { readTicket } from './ticketState'

/** The entry behind this page, from the first load to the end. */
export function useTicket(entryId: string) {
  const { data, error, updatedAt, refresh } = usePolling(entryId, () => getPlace(entryId), {
    isFinal: (answer) =>
      isUnknown(answer.error) || (answer.data !== null && isFinished(answer.data)),
  })
  // Known from the leave request itself, so a failed refresh cannot show the old place.
  const [hasLeft, setHasLeft] = useState(false)
  const [noShowsAtCall, setNoShowsAtCall] = useState<number | null>(null)
  const [seenUncalled, setSeenUncalled] = useState(false)

  const place = data && hasLeft ? { ...data, status: 'left' as const } : data
  if (place?.status === 'called' && place.no_show_count !== noShowsAtCall) {
    setNoShowsAtCall(place.no_show_count)
  }
  if (place && place.status !== 'called' && !seenUncalled) setSeenUncalled(true)

  const endedAt = place && isFinished(place) ? place.business_id : null
  useEffect(() => {
    if (endedAt) forgetEntry(endedAt, entryId)
  }, [endedAt, entryId])

  return {
    ticket: place && { place, state: readTicket(place, noShowsAtCall) },
    isUnknown: isUnknown(error),
    /** The call came while this page was open. */
    sawTheCall: seenUncalled && place?.status === 'called',
    // After leaving, no answer can change the page.
    failed: Boolean(error) && !hasLeft,
    updatedAt,
    refresh,
    markLeft: () => {
      setHasLeft(true)
      refresh()
    },
  }
}
