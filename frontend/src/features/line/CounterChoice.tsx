import { type ReactNode, useState } from 'react'
import { useNavigate } from 'react-router'
import type { Counter } from '../../api/services'
import { Button } from '../../ui/Button'
import { Notice } from '../../ui/Notice'
import { Sheet } from '../../ui/Sheet'
import { OtherService } from './NothingToRun'
import { useHold } from './useHold'
import type { ServicePlaces } from './usePlaces'
import { useTapGuard } from './useTapGuard'

interface CounterChoiceProps {
  service: ServicePlaces
  accountId: string
  hasOthers: boolean
  /** Where this person works until they choose another one. */
  current: Counter | null
  notices: ReactNode
  onHeld: (counter: Counter) => void
  onRefused: () => void
}

export function CounterChoice(props: CounterChoiceProps) {
  const { service, accountId, hasOthers, current, notices, onHeld, onRefused } = props
  const navigate = useNavigate()
  const [askedId, setAskedId] = useState<string | null>(null)
  const { busy, problem, hold } = useHold({ onHeld, onRefused })
  const guarded = useTapGuard(String(askedId))
  // Read from the list, so the question goes away when the colleague leaves.
  const asked = service.counters.find(({ id, held_by }) => id === askedId && held_by)
  const stay = () => void navigate('/work', { replace: true })

  function choose(counter: Counter) {
    if (counter.held_by?.id === accountId) stay()
    else if (counter.held_by) setAskedId(counter.id)
    else void hold(counter, false)
  }

  async function takeOver(counter: Counter) {
    await hold(counter, true)
    setAskedId(null)
  }

  return (
    <div className="max-w-107">
      <h1 className="text-headline font-strong">Choose your counter</h1>
      <p className="mt-4 text-lead">
        For <bdi>{service.name}</bdi>
      </p>
      {hasOthers && <OtherService />}
      <div className="mt-6 space-y-2">
        {problem ? <Notice error>{problem}</Notice> : notices}
      </div>
      <ul className="-mx-5 my-6 space-y-0.5 md:mx-0">
        {service.counters.map((counter) => (
          <li key={counter.id}>
            <button
              type="button"
              aria-disabled={busy}
              onClick={guarded(() => choose(counter))}
              className="flex min-h-18 w-full items-center justify-between gap-5 bg-floor px-5 py-4 text-start -outline-offset-3 active:bg-ink active:text-paper"
            >
              <span className="text-lead font-control">{counter.label}</span>{' '}
              <span className="text-end">{describeHolder(counter, accountId)}</span>
            </button>
          </li>
        ))}
      </ul>
      {current && (
        <Button look="secondary" onClick={stay}>
          Stay at {current.label}
        </Button>
      )}
      <Sheet
        open={asked !== undefined}
        onClose={guarded(() => !busy && setAskedId(null))}
        title={`Take over ${asked?.label}?`}
      >
        {asked && (
          <>
            <p className="mt-2 text-lead">
              {asked.held_by?.name} works there now, and will have to choose another counter.
            </p>
            <div className="mt-8 space-y-2">
              <Button look="secondary" busy={busy} onClick={guarded(() => void takeOver(asked))}>
                Take over {asked.label}
              </Button>
              <Button busy={busy} onClick={guarded(() => setAskedId(null))}>
                Choose another counter
              </Button>
            </div>
          </>
        )}
      </Sheet>
    </div>
  )
}

function describeHolder({ held_by }: Counter, accountId: string): string {
  if (!held_by) return 'Free'
  return held_by.id === accountId ? 'You are here' : `${held_by.name} is here`
}
