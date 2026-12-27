import type { Queue } from '../../api/queues'
import { Button } from '../../ui/Button'
import { Sheet } from '../../ui/Sheet'
import type { Line } from './lineState'
import { askToEnd, nameOf } from './words'

interface OptionsSheetsProps {
  open: 'options' | 'end' | null
  line: Line
  busy: boolean
  onChangeQueue: (queue: Queue, action: 'stop' | 'reopen' | 'end') => void
  onAskToEnd: () => void
  onChangeCounter: () => void
  onClose: () => void
}

/** What staff need a few times a day. Ending the line asks first. */
export function OptionsSheets(props: OptionsSheetsProps) {
  const { open, line, busy, onChangeQueue, onAskToEnd, onChangeCounter, onClose } = props
  const { queue, current, waiting } = line
  return (
    <>
      <Sheet open={open === 'options'} onClose={onClose} title="Line options">
        <div className="mt-6 space-y-2">
          {queue?.status === 'open' && (
            <Button look="secondary" busy={busy} onClick={() => onChangeQueue(queue, 'stop')}>
              Stop new clients
            </Button>
          )}
          {queue?.status === 'stopped' && (
            <Button look="secondary" busy={busy} onClick={() => onChangeQueue(queue, 'reopen')}>
              Reopen the line
            </Button>
          )}
          {current ? (
            <p className="py-3">
              Finish with {nameOf(current)} or put them back before you change counter.
            </p>
          ) : (
            <Button look="secondary" busy={busy} onClick={onChangeCounter}>
              Change counter
            </Button>
          )}
          {queue && (
            <Button look="danger" busy={busy} onClick={onAskToEnd}>
              End the line
            </Button>
          )}
          <Button look="secondary" busy={busy} onClick={onClose}>
            Close
          </Button>
        </div>
      </Sheet>
      <Sheet open={open === 'end'} onClose={onClose} title="End the line?">
        <p className="mt-2 text-lead">{askToEnd(waiting.length)}</p>
        <div className="mt-8 space-y-2">
          <Button look="danger" busy={busy} onClick={() => queue && onChangeQueue(queue, 'end')}>
            End the line
          </Button>
          <Button busy={busy} onClick={onClose}>
            Keep the line
          </Button>
        </div>
      </Sheet>
    </>
  )
}
