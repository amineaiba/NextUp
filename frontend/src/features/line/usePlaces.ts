import { useEffect, useState } from 'react'
import { type Counter, getSetup, type Service, type ServiceSetup } from '../../api/setup'
import { usePolling } from '../../api/usePolling'
import { describeLost } from './words'

export interface Workplace {
  service: Service
  counter: Counter
}

/** Where this person can work, and where they work now. */
export function usePlaces(accountId: string, isChanging: boolean) {
  const [chosen, setChosen] = useState<Workplace | null>(null)
  const [lost, setLost] = useState<{ counterId: string; seen: ServiceSetup[] | null } | null>(null)
  const { data, error, updatedAt, refresh } = usePolling('places', getSetup, {
    // At a counter, the line itself tells when the counter is lost.
    isFinal: (answer) => !isChanging && findHeld(answer.data, accountId) !== null,
  })
  // Polling stopped at the counter, and the choice needs to know who is where now.
  useEffect(() => {
    if (isChanging) refresh()
  }, [isChanging, refresh])

  // The list from before the loss still says the counter is theirs.
  const places = lost && lost.seen === data ? null : data
  const lostCounter = places
    ?.flatMap(({ counters }) => counters)
    .find(({ id }) => id === lost?.counterId)

  return {
    places,
    workplace: chosen ?? findHeld(places, accountId),
    lostReason: lost && places ? describeLost(lostCounter) : null,
    error,
    updatedAt,
    refresh,
    workAt: (workplace: Workplace) => {
      setLost(null)
      setChosen(workplace)
    },
    loseCounter: (counterId: string) => {
      setLost({ counterId, seen: data })
      setChosen(null)
      refresh()
    },
  }
}

function findHeld(places: ServiceSetup[] | null, accountId: string): Workplace | null {
  for (const service of places ?? []) {
    const counter = service.counters.find(({ held_by }) => held_by?.id === accountId)
    if (counter) return { service, counter }
  }
  return null
}
