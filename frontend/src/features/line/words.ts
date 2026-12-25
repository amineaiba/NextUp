import { ConnectionError } from '../../api/client'
import type { NamedEntry } from '../../api/counters'
import type { Queue } from '../../api/queues'
import type { Counter } from '../../api/services'

export const NOT_HELD = 'You are not at this counter any more.'

export function nameOf({ ticket_number, name }: NamedEntry): string {
  return `${ticket_number} ${name}`
}

export function describeQueue(queue: Queue | null): string {
  if (!queue) return 'The line is closed.'
  return queue.status === 'open' ? 'The line is open.' : 'New clients cannot join.'
}

/** The options were opened for this queue, and it is not the live one any more. */
export function describeOtherQueue(openedFor: string | null): string {
  return openedFor
    ? 'That line has already ended, so nothing was changed.'
    : 'Someone else opened the line.'
}

export function describeWaiting(count: number): string {
  return count === 0 ? 'Nobody waiting' : `${count} waiting`
}

export function describeEmpty(queue: Queue): string {
  return queue.status === 'open'
    ? 'The line is empty. Clients join with the QR code, or you add them.'
    : 'The line is empty. Reopen it for new clients, or end it.'
}

export function describeMissed(noShowCount: number): string | null {
  if (noShowCount === 0) return null
  return noShowCount === 1 ? 'Missed 1 turn' : `Missed ${noShowCount} turns`
}

export function describeCalledAt(calledAt: string, now: number): string {
  const minutes = Math.max(0, Math.floor((now - Date.parse(calledAt)) / 60_000))
  if (minutes === 0) return 'Called just now'
  if (minutes === 1) return 'Called 1 minute ago'
  if (minutes < 120) return `Called ${minutes} minutes ago`
  return `Called ${Math.floor(minutes / 60)} hours ago`
}

export function askToEnd(waiting: number): string {
  if (waiting === 0) return 'Nobody is waiting. A new line starts again from number 1.'
  const who = waiting === 1 ? '1 client still waits' : `${waiting} clients still wait`
  return `${who} and will not be called. A new line starts again from number 1.`
}

/** Both read the answer: the server decides if the client still waits. */
export function describeNoShow(client: NamedEntry): string {
  return client.status === 'waiting'
    ? `${nameOf(client)} moved to the last place.`
    : `${nameOf(client)} is out of the line after another no-show.`
}

export function describePutBack(client: NamedEntry): string {
  return client.status === 'waiting'
    ? `${nameOf(client)} is back in their old place.`
    : `${nameOf(client)} is out of the line again.`
}

/** Why this person is not at their counter any more. `counter` is how it is now. */
export function describeLost(counter: Counter | undefined): string {
  if (!counter) return NOT_HELD
  if (!counter.is_active) return `${counter.label} was turned off. Choose another counter.`
  if (counter.held_by) return `${counter.held_by.name} took over ${counter.label}.`
  return `You left ${counter.label} in another tab.`
}

/** Without an answer, the action may still have worked. */
export function describeProblem(error: unknown): string {
  return error instanceof ConnectionError
    ? 'No connection. Check your internet, then look at the line before you try again.'
    : 'This did not work. Wait a moment, then try again.'
}
