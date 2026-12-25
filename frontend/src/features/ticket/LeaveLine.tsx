import { useState } from 'react'
import { Button } from '../../ui/Button'
import { Notice } from '../../ui/Notice'
import { Sheet } from '../../ui/Sheet'
import type { TicketState } from './ticketState'
import { useLeave } from './useLeave'

interface LeaveLineProps {
  entryId: string
  /** A new state closes the question: the call must never be behind it. */
  during: TicketState['kind']
  onLeft: () => void
  onAlreadyOver: () => void
}

export function LeaveLine({ entryId, during, onLeft, onAlreadyOver }: LeaveLineProps) {
  const [askedDuring, setAskedDuring] = useState<TicketState['kind'] | null>(null)
  const { busy, problem, leave, clearProblem } = useLeave(entryId, { onLeft, onAlreadyOver })
  if (askedDuring !== null && askedDuring !== during) setAskedDuring(null)

  function ask() {
    // A request that outlived the last question may have failed since.
    clearProblem()
    setAskedDuring(during)
  }

  function stay() {
    // The client may be out already, so do not say they stay.
    if (!busy) setAskedDuring(null)
  }

  return (
    <>
      <Button look="secondary" onClick={ask}>
        Leave the line
      </Button>
      <Sheet open={askedDuring === during} onClose={stay} title="Leave the line?">
        <p className="mt-2 text-lead">You lose your number and your place.</p>
        <div className="mt-8 space-y-2">
          {problem && <Notice error>{problem}</Notice>}
          <Button look="danger" busy={busy} onClick={leave}>
            Leave the line
          </Button>
          {/* Last, so a double tap on the button of the page lands on the safe one. */}
          <Button busy={busy} onClick={stay}>
            Stay in the line
          </Button>
        </div>
      </Sheet>
    </>
  )
}
