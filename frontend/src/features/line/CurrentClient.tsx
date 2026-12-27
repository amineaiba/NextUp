import type { CurrentClient as Client } from '../../api/counters'
import { Button } from '../../ui/Button'
import { TicketNumber } from '../../ui/TicketNumber'
import { useNow } from './useNow'
import { describeCalledAt, describeMissed } from './words'

interface CurrentClientProps {
  client: Client
  busy: boolean
  onNoShow: () => void
  onPutBack: () => void
}

/** Yellow, because this number is being called now. */
export function CurrentClient({ client, busy, onNoShow, onPutBack }: CurrentClientProps) {
  const now = useNow()
  const missed = describeMissed(client.no_show_count)
  return (
    <section aria-label="At your counter" className="-mx-5 mt-6 bg-signal px-5 pt-6 pb-5 md:mx-0">
      <h2>
        <span className="block max-w-44">
          <TicketNumber value={client.ticket_number} />
        </span>{' '}
        <bdi className="mt-4 block text-title font-strong">{client.name}</bdi>
      </h2>
      <p className="mt-1">
        {describeCalledAt(client.called_at, now)}
        {missed && `. ${missed}.`}
      </p>
      <div className="mt-5 grid grid-cols-2 gap-2">
        <Button look="secondary" busy={busy} onClick={onNoShow}>
          No-show
        </Button>
        <Button look="secondary" busy={busy} onClick={onPutBack}>
          Put back
        </Button>
      </div>
    </section>
  )
}
