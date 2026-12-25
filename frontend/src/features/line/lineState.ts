import type { CurrentClient, NamedEntry } from '../../api/counters'
import type { BoardEntry, Queue } from '../../api/queues'

/** What the server said, or what an own action just changed. */
export interface LineData {
  queue: Queue | null
  current: CurrentClient | null
  entries: BoardEntry[]
}

export interface Line {
  queue: Queue | null
  /** The client at this counter. */
  current: CurrentClient | null
  /** In calling order. */
  waiting: BoardEntry[]
  elsewhere: BoardEntry[]
  out: BoardEntry[]
}

export function readLine({ queue, current, entries }: LineData): Line {
  // Two requests, so the list can be a moment older than the client at the counter.
  const others = entries.filter((entry) => entry.id !== current?.id)
  const withStatus = (status: BoardEntry['status']) => others.filter((e) => e.status === status)
  return {
    queue,
    current,
    waiting: withStatus('waiting'),
    elsewhere: withStatus('called'),
    out: withStatus('no_show'),
  }
}

export type MainAction =
  | { does: 'open'; label: 'Open the line' }
  | { does: 'next'; label: 'Call next' | 'Finish and call next' | 'Finish' }
  | { does: 'nothing'; label: 'Call next' }

/** The one big button. Its label says all it will do. */
export function mainAction({ queue, current, waiting }: Line): MainAction {
  if (current) {
    return { does: 'next', label: waiting.length > 0 ? 'Finish and call next' : 'Finish' }
  }
  if (!queue) return { does: 'open', label: 'Open the line' }
  return { does: waiting.length > 0 ? 'next' : 'nothing', label: 'Call next' }
}

/** The line after an own action, until the next answer of the server. */
export function withCurrent(line: LineData, called: NamedEntry | null): LineData {
  const known = line.entries.find((entry) => entry.id === called?.id)
  const current = called && {
    ...called,
    no_show_count: known?.no_show_count ?? 0,
    called_at: new Date().toISOString(),
  }
  const entries = without(line.entries, line.current?.id)
  // They joined after the last answer.
  if (current && !known) entries.push({ ...current, counter_label: null })
  return { ...line, current, entries }
}

export function without(entries: BoardEntry[], entryId: string | undefined): BoardEntry[] {
  return entries.filter((entry) => entry.id !== entryId)
}
