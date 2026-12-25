import { useState } from 'react'
import { ApiError } from '../../api/client'
import * as counters from '../../api/counters'
import { type BoardEntry, changeQueue, openQueue, type Queue, removeEntry } from '../../api/queues'
import { type LineData, readLine, without, withCurrent } from './lineState'
import type { Workplace } from './usePlaces'
import { describeNoShow, describeProblem, describePutBack, nameOf } from './words'

export interface Message {
  text: string
  error?: boolean
}

const LINE_CHANGED = 'The line changed just before you tapped.'
const QUEUE_CHANGED = 'Someone else changed the line just before you.'

interface LineOutcome {
  onChange: (line: LineData) => void
  /** It is not known what the server did, or it said no. */
  onUnsure: () => void
  onLost: () => void
}

/** Everything staff do with the line. One at a time: while one runs, the others do nothing. */
export function useLineActions(
  { service, counter }: Workplace,
  line: LineData | null,
  { onChange, onUnsure, onLost }: LineOutcome,
) {
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<Message | null>(null)

  async function run(refusal: string, action: (seen: LineData) => Promise<Message | null>) {
    if (busy || !line) return
    setBusy(true)
    setMessage(null)
    try {
      setMessage(await action(line))
    } catch (error) {
      if (counters.isNotHeld(error)) return onLost()
      onUnsure()
      const isRefusal = error instanceof ApiError && error.status === 409
      setMessage({ error: true, text: isRefusal ? refusal : describeProblem(error) })
    } finally {
      setBusy(false)
    }
  }

  const callNext = () =>
    run('The line has ended, so nobody was called.', async (seen) => {
      const called = await counters.callNext(counter.id, seen.current?.id ?? null)
      onChange(withCurrent(seen, called))
      const expectedCall = readLine(seen).waiting.length > 0
      if (expectedCall && !called) return { text: `${LINE_CHANGED} Nobody was called.` }
      if (!expectedCall && called) return { text: `${LINE_CHANGED} ${nameOf(called)} is called.` }
      return null
    })

  const callNow = (entry: BoardEntry) => {
    const notCalled = `${nameOf(entry)} was not called.`
    const reason =
      entry.status === 'no_show' ? 'They may have a new number in the line.' : LINE_CHANGED
    return run(`${notCalled} ${reason}`, async (seen) => {
      const called = await counters.callClient(counter.id, entry.id, seen.current?.id ?? null)
      onChange(withCurrent(seen, called))
      return called?.id === entry.id ? null : { error: true, text: `${notCalled} ${LINE_CHANGED}` }
    })
  }

  const release = (
    client: counters.CurrentClient,
    send: typeof counters.putBack,
    describe: (released: counters.NamedEntry) => string,
  ) =>
    run(`${nameOf(client)} is not at your counter any more.`, async (seen) => {
      const released = await send(counter.id, client.id)
      onChange(withCurrent(seen, null))
      const isInLine = seen.entries.some(({ id }) => id === client.id)
      return {
        text: isInLine
          ? describe(released)
          : `${nameOf(client)} left your counter. Their line has ended.`,
      }
    })

  const setQueue = (action: () => Promise<Queue>) =>
    run(QUEUE_CHANGED, async (seen) => {
      const queue = await action()
      const isSame = queue.id === seen.queue?.id && queue.status !== 'ended'
      onChange({
        ...seen,
        queue: queue.status === 'ended' ? null : queue,
        entries: isSame ? seen.entries : [],
      })
      return null
    })

  return {
    busy,
    message,
    say: setMessage,
    callNext,
    callNow,
    noShow: (client: counters.CurrentClient) =>
      release(client, counters.markNoShow, describeNoShow),
    putBack: (client: counters.CurrentClient) =>
      release(client, counters.putBack, describePutBack),
    remove: (entry: BoardEntry) =>
      run(`${nameOf(entry)} was already out of the line.`, async (seen) => {
        await removeEntry(entry.id)
        onChange({ ...seen, entries: without(seen.entries, entry.id) })
        return { text: `${nameOf(entry)} was removed from the line.` }
      }),
    open: () => setQueue(() => openQueue(service.id)),
    changeQueue: (queue: Queue, action: 'stop' | 'reopen' | 'end') =>
      setQueue(() => changeQueue(queue.id, action)),
  }
}
