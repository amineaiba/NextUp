import type { DisplayQueue } from '../../api/display'

export function formatTime(date: Date | number): string {
  return new Date(date).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}

export function describeWaiting(waiting: number): string {
  return waiting === 0 ? 'Nobody waiting' : `${waiting} waiting`
}

export function describeHidden(hidden: number): string {
  return hidden === 1 ? '1 older number is not shown' : `${hidden} older numbers are not shown`
}

/** The newest call of the whole room, as a sentence for screen readers. */
export function describeLatestCall(queues: DisplayQueue[]): string {
  const [latest] = queues
    .flatMap(({ service_name, called }) => called.map((call) => ({ service_name, ...call })))
    .sort((a, b) => Date.parse(b.called_at) - Date.parse(a.called_at))
  return latest
    ? `Number ${latest.ticket_number}, ${latest.service_name}, go to ${latest.counter_label}`
    : ''
}
