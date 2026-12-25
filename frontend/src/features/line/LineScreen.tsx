import { useNavigate, useSearchParams } from 'react-router'
import { useAccount } from '../../api/session'
import { Notice, StaleNotice } from '../../ui/Notice'
import { CounterChoice } from './CounterChoice'
import { Loading, LoadProblem } from './LoadState'
import { NothingToRun } from './NothingToRun'
import { ServiceChoice } from './ServiceChoice'
import { usePlaces } from './usePlaces'
import { WorkScreen } from './WorkScreen'

/** Choose a service, then a counter, then run the line. `?service=` opens the choice again. */
export function LineScreen() {
  const account = useAccount()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const isChanging = params.has('service')
  const { places, workplace, lostReason, failed, updatedAt, refresh, workAt, loseCounter } =
    usePlaces(account.id, isChanging)

  if (workplace && !isChanging) {
    const toCounters = `?service=${workplace.service.id}`
    return (
      <WorkScreen
        key={workplace.counter.id}
        workplace={workplace}
        onLost={() => {
          loseCounter(workplace.counter.id)
          void navigate(toCounters, { replace: true })
        }}
        onChangeCounter={() => void navigate(toCounters)}
      />
    )
  }
  if (!places) return failed ? <LoadProblem onRetry={refresh} /> : <Loading />

  const usable = places.map((place) => ({
    ...place,
    counters: place.counters.filter(({ is_active }) => is_active),
  }))
  const service =
    usable.length === 1 ? usable[0] : usable.find(({ id }) => id === params.get('service'))
  const notices = (
    <>
      {lostReason && <Notice>{lostReason}</Notice>}
      {failed && <StaleNotice updatedAt={updatedAt} />}
    </>
  )
  if (usable.length === 0 || service?.counters.length === 0) {
    return <NothingToRun service={service} hasOthers={usable.length > 1} notices={notices} />
  }
  if (!service) return <ServiceChoice services={usable} notices={notices} />
  return (
    <CounterChoice
      key={service.id}
      service={service}
      accountId={account.id}
      hasOthers={usable.length > 1}
      current={workplace?.counter ?? null}
      notices={notices}
      onRefused={refresh}
      onHeld={(counter) => {
        workAt({ service, counter })
        void navigate('/work', { replace: true })
      }}
    />
  )
}
