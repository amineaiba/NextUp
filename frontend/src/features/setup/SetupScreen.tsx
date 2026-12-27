import { useEffect, useRef } from 'react'
import { useAccount } from '../../api/session'
import { LoadState } from '../../ui/LoadState'
import { StaleNotice } from '../../ui/Notice'
import { FirstStep } from './FirstStep'
import { ServiceList } from './ServiceList'
import { useSetup } from './useSetup'

export function SetupScreen() {
  const { business_id } = useAccount()
  const { services, error, updatedAt, refresh, said, actions } = useSetup()
  const heading = useRef<HTMLHeadingElement>(null)
  const [first] = services ?? []
  const hasCounter = services?.some(({ counters }) => counters.length > 0)

  // A finished step takes its form away, and the focus with it.
  useEffect(() => {
    if (document.activeElement === document.body) heading.current?.focus()
  }, [first?.id, hasCounter])

  return (
    <>
      <h1 ref={heading} tabIndex={-1} className="mb-6 text-headline font-strong outline-none">Setup</h1>
      <p role="status" className="sr-only">
        {said}
      </p>
      {services && error !== null && (
        <div className="mb-6 max-w-107">
          <StaleNotice updatedAt={updatedAt} />
        </div>
      )}
      {!services ? (
        <LoadState error={error} onRetry={refresh} />
      ) : !first ? (
        <FirstStep
          key="service"
          title="Add your first service"
          intro="A service is one thing people wait for. Each one gets its own line."
          thing="service"
          label="Name of the service"
          hint="For example, Consultation. Clients see it."
          button="Add the service"
          taken={[]}
          save={actions.addService}
        />
      ) : !hasCounter ? (
        <FirstStep
          key="counter"
          title="Add your first counter"
          intro={
            <>
              A counter is the place where you serve clients of <bdi>{first.name}</bdi>.
            </>
          }
          thing="counter"
          label="Name of the counter"
          hint="For example, Counter 1 or Room 2. Called clients go there."
          button="Add the counter"
          taken={[]}
          save={(label) => actions.addCounter(first.id, label)}
        />
      ) : (
        <ServiceList services={services} businessId={business_id} actions={actions} />
      )}
    </>
  )
}
