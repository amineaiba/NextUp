import type { ServiceSetup } from '../../api/setup'
import { TextButton } from '../../ui/TextButton'
import { CounterRow } from './CounterRow'
import { NameForm } from './NameForm'
import { useInPlace } from './useInPlace'
import type { SetupActions } from './useSetup'

interface ServiceSectionProps {
  service: ServiceSetup
  otherNames: string[]
  actions: SetupActions
}

export function ServiceSection({ service, otherNames, actions }: ServiceSectionProps) {
  const rename = useInPlace()
  const add = useInPlace()
  const labels = service.counters.map(({ label }) => label)

  return (
    <section aria-label={service.name}>
      {rename.open ? (
        <NameForm
          thing="service"
          label="Name of the service"
          button="Save"
          current={service.name}
          taken={otherNames}
          save={(name) => actions.renameService(service.id, name)}
          onSaved={rename.hide}
          onCancel={rename.hide}
        />
      ) : (
        <div className="flex flex-wrap items-start justify-between gap-x-4">
          <h2 className="grow basis-48 py-1 text-title font-strong">{service.name}</h2>
          <div className="-mx-2 shrink-0 md:me-3">
            <TextButton
              ref={rename.opener}
              aria-label={`Rename ${service.name}`}
              onClick={rename.show}
            >
              Rename
            </TextButton>
          </div>
        </div>
      )}

      {service.counters.length > 0 ? (
        <ul className="-mx-5 mt-3 space-y-0.5 md:mx-0">
          {service.counters.map((counter) => (
            <CounterRow
              key={counter.id}
              counter={counter}
              otherLabels={service.counters.filter((c) => c !== counter).map((c) => c.label)}
              onRename={(label) => actions.renameCounter(service.id, counter.id, label)}
              onTurn={(on) => actions.turnCounter(service.id, counter.id, on)}
            />
          ))}
        </ul>
      ) : (
        <p className="mt-1">No counter yet. Add one to call clients of this service.</p>
      )}

      <div className="mt-2">
        {add.open ? (
          <NameForm
            thing="counter"
            label="Name of the new counter"
            button="Add"
            taken={labels}
            save={(label) => actions.addCounter(service.id, label)}
            onSaved={add.hide}
            onCancel={add.hide}
          />
        ) : (
          <div className="-ms-2">
            <TextButton
              ref={add.opener}
              aria-label={`Add a counter to ${service.name}`}
              onClick={add.show}
            >
              Add a counter
            </TextButton>
          </div>
        )}
      </div>
    </section>
  )
}
