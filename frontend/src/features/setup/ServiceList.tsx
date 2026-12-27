import type { ServiceSetup } from '../../api/setup'
import { Button } from '../../ui/Button'
import { NameForm } from './NameForm'
import { ReadySection } from './ReadySection'
import { ServiceSection } from './ServiceSection'
import { useInPlace } from './useInPlace'
import type { SetupActions } from './useSetup'

interface ServiceListProps {
  services: ServiceSetup[]
  businessId: string
  actions: SetupActions
}

export function ServiceList({ services, businessId, actions }: ServiceListProps) {
  const add = useInPlace()
  return (
    <div className="grid gap-12 lg:grid-cols-[minmax(0,1fr)_minmax(0,24rem)] lg:gap-16">
      <div className="space-y-10">
        {services.map((service) => (
          <ServiceSection
            key={service.id}
            service={service}
            otherNames={services.filter(({ id }) => id !== service.id).map(({ name }) => name)}
            actions={actions}
          />
        ))}
        <div className="max-w-107">
          {add.open ? (
            <NameForm
              thing="service"
              label="Name of the new service"
              button="Add"
              taken={services.map(({ name }) => name)}
              save={actions.addService}
              onSaved={add.hide}
              onCancel={add.hide}
            />
          ) : (
            <Button ref={add.opener} look="secondary" onClick={add.show}>
              Add a service
            </Button>
          )}
        </div>
      </div>
      <ReadySection businessId={businessId} />
    </div>
  )
}
