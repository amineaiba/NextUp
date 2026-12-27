import type { ReactNode } from 'react'
import type { BoardEntry } from '../../api/queues'
import { TextButton } from '../../ui/TextButton'
import type { Line } from './lineState'
import { describeEmpty, describeMissed, describeWaiting } from './words'

interface ClientListsProps {
  line: Line
  onChoose: (entry: BoardEntry) => void
  onAdd: () => void
}

export function ClientLists({ line, onChoose, onAdd }: ClientListsProps) {
  const { queue, waiting, elsewhere, out } = line
  if (!queue) return null

  const choices = (entries: BoardEntry[]) =>
    entries.map((entry) => (
      <li key={entry.id}>
        <button
          type="button"
          onClick={() => onChoose(entry)}
          className="block w-full scroll-mb-40 bg-floor px-5 py-3 text-start -outline-offset-3 active:bg-ink active:text-paper"
        >
          <Client entry={entry} note={describeMissed(entry.no_show_count)} />
        </button>
      </li>
    ))

  return (
    <div className="space-y-8">
      <section>
        <div className="flex flex-wrap items-center gap-x-4">
          <h2 className="grow basis-40 text-title font-strong">{describeWaiting(waiting.length)}</h2>
          {queue.status === 'open' && (
            <div className="-mx-2 shrink-0">
              <TextButton onClick={onAdd}>Add a client</TextButton>
            </div>
          )}
        </div>
        {waiting.length === 0 && <p className="mt-1">{describeEmpty(queue)}</p>}
        <Rows>{choices(waiting)}</Rows>
      </section>
      {elsewhere.length > 0 && (
        <section>
          <h2 className="text-lead font-strong">At other counters</h2>
          <Rows>
            {elsewhere.map((entry) => (
              <li key={entry.id} className="px-5 py-2">
                <Client entry={entry} note={entry.counter_label} />
              </li>
            ))}
          </Rows>
        </section>
      )}
      {out.length > 0 && (
        <section>
          <h2 className="text-lead font-strong">Out after no-shows</h2>
          <Rows>{choices(out)}</Rows>
        </section>
      )}
    </div>
  )
}

function Rows({ children }: { children: ReactNode }) {
  return <ul className="-mx-5 mt-3 space-y-0.5 empty:hidden">{children}</ul>
}

function Client({ entry, note }: { entry: BoardEntry; note: string | null }) {
  return (
    <span className="flex min-h-9 flex-wrap items-center gap-x-4">
      <span className="min-w-12 text-title font-strong">{entry.ticket_number}</span>{' '}
      <bdi className="grow basis-24 text-lead">{entry.name}</bdi>{' '}
      {note && <span className="text-end">{note}</span>}
    </span>
  )
}
