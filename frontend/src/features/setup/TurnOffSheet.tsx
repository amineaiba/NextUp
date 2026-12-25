import { Button } from '../../ui/Button'
import { Notice } from '../../ui/Notice'
import { Sheet } from '../../ui/Sheet'

interface TurnOffSheetProps {
  open: boolean
  label: string
  /** "Lina is", or "You are". Null when nobody holds the counter any more. */
  holder: string | null
  busy: boolean
  problem: string | null
  onTurnOff: () => void
  onClose: () => void
}

export function TurnOffSheet(props: TurnOffSheetProps) {
  const { open, label, holder, busy, problem, onTurnOff, onClose } = props
  return (
    <Sheet open={open} onClose={onClose} title={`Turn off ${label}?`}>
      <p className="mt-2 text-lead">
        {holder
          ? `${holder} at this counter now. Finish with the client there first.`
          : 'Nobody is at this counter now.'}
      </p>
      <div className="mt-8 space-y-2">
        {problem && <Notice error>{problem}</Notice>}
        <Button look="danger" busy={busy} onClick={onTurnOff}>
          Turn it off
        </Button>
        <Button busy={busy} onClick={onClose}>
          Keep it on
        </Button>
      </div>
    </Sheet>
  )
}
