import { useState } from 'react'
import {
  type Counter,
  createCounter,
  createService,
  getSetup,
  renameService,
  type ServiceSetup,
  updateCounter,
} from '../../api/setup'
import { usePolling } from '../../api/usePolling'

export type SetupActions = ReturnType<typeof useSetup>['actions']

/** The services and counters of the business. Each action fails when the server says no. */
export function useSetup() {
  const { data, error, updatedAt, refresh, edit } = usePolling('setup', getSetup)
  const [said, setSaid] = useState('')

  function editCounters(serviceId: string, change: (counters: Counter[]) => Counter[]) {
    edit((services) =>
      services.map((service) =>
        service.id === serviceId ? { ...service, counters: change(service.counters) } : service,
      ),
    )
  }

  function replaceCounter(serviceId: string, saved: Counter) {
    editCounters(serviceId, (counters) =>
      counters.map((counter) => (counter.id === saved.id ? saved : counter)),
    )
  }

  const actions = {
    async addService(name: string) {
      const saved = await createService(name)
      edit((services) => addOnce(services, { ...saved, counters: [] }))
      setSaid(`${saved.name} was added.`)
    },
    async renameService(serviceId: string, name: string) {
      const saved = await renameService(serviceId, name)
      edit((services) =>
        services.map((service) => (service.id === serviceId ? { ...service, ...saved } : service)),
      )
      setSaid(`The service is now called ${saved.name}.`)
    },
    async addCounter(serviceId: string, label: string) {
      const saved = await createCounter(serviceId, label)
      editCounters(serviceId, (counters) => addOnce(counters, saved))
      setSaid(`${saved.label} was added.`)
    },
    async renameCounter(serviceId: string, counterId: string, label: string) {
      const saved = await updateCounter(counterId, { label })
      replaceCounter(serviceId, saved)
      setSaid(`The counter is now called ${saved.label}.`)
    },
    async turnCounter(serviceId: string, counterId: string, on: boolean) {
      const saved = await updateCounter(counterId, { is_active: on })
      replaceCounter(serviceId, saved)
      setSaid(`${saved.label} is ${on ? 'on' : 'off'}.`)
    },
  }

  return { services: data && sortByName(data), error, updatedAt, refresh, said, actions }
}

/** A poll that answered during the save may have brought the new item already. */
function addOnce<T extends { id: string }>(items: T[], added: T): T[] {
  return items.some(({ id }) => id === added.id) ? items : [...items, added]
}

/** Counter 2 comes before Counter 10. */
function sortByName(services: ServiceSetup[]): ServiceSetup[] {
  const compare = new Intl.Collator(undefined, { numeric: true }).compare
  return services
    .map((service) => ({
      ...service,
      counters: service.counters.toSorted((a, b) => compare(a.label, b.label)),
    }))
    .toSorted((a, b) => compare(a.name, b.name))
}
