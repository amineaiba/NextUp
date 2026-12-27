import type { CurrentClient } from '../../api/counters'
import type { BoardEntry } from '../../api/queues'
import { Button } from '../../ui/Button'
import { Sheet } from '../../ui/Sheet'
import { describeMissed, nameOf } from './words'

interface ClientSheetProps {
  /** The chosen client, or null while the sheet is closed. */
  entry: BoardEntry | null
  current: CurrentClient | null
  busy: boolean
  onCall: (entry: BoardEntry) => void
  onRemove: (entry: BoardEntry) => void
  onClose: () => void
}

export function ClientSheet(props: ClientSheetProps) {
  const { entry, current, busy, onCall, onRemove, onClose } = props
  const missed = entry && describeMissed(entry.no_show_count)
  return (
    <Sheet open={entry !== null} onClose={onClose} title={entry ? nameOf(entry) : ''}>
      {entry && (
        <>
          <div className="mt-2 text-lead">
            {missed && <p>{missed}.</p>}
            {current && <p>{nameOf(current)} is at your counter now.</p>}
          </div>
          <div className="mt-8 space-y-2">
            <Button busy={busy} onClick={() => onCall(entry)}>
              {current ? 'Finish and call this client' : 'Call now'}
            </Button>
            <Button look="danger" busy={busy} onClick={() => onRemove(entry)}>
              Remove from the line
            </Button>
            <Button look="secondary" busy={busy} onClick={onClose}>
              Close
            </Button>
          </div>
        </>
      )}
    </Sheet>
  )
}
