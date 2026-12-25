import { useEffect, useState } from 'react'
import { type Counter, listCounters, listServices, type Service } from '../../api/services'
import { usePolling } from '../../api/usePolling'
import { describeLost } from './words'

export interface ServicePlaces extends Service {
  counters: Counter[]
}

export interface Workplace {
  service: Service
  counter: Counter
}

// shortcut: one request per service, add an endpoint when a business has dozens of them.
async function loadPlaces(): Promise<ServicePlaces[]> {
  const services = await listServices()
  return Promise.all(
    services.map(async (service) => ({ ...service, counters: await listCounters(service.id) })),
  )
}

/** Where this person can work, and where they work now. */
export function usePlaces(accountId: string, isChanging: boolean) {
  const [chosen, setChosen] = useState<Workplace | null>(null)
  const [lost, setLost] = useState<{ counterId: string; seen: ServicePlaces[] | null } | null>(null)
  const { data, error, updatedAt, refresh } = usePolling('places', loadPlaces, {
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
    failed: Boolean(error),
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

function findHeld(places: ServicePlaces[] | null, accountId: string): Workplace | null {
  for (const service of places ?? []) {
    const counter = service.counters.find(({ held_by }) => held_by?.id === accountId)
    if (counter) return { service, counter }
  }
  return null
}
