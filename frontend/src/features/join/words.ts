import { ApiError, ConnectionError } from '../../api/client'

export const LINE_CLOSED = 'This line just closed, so it takes no new people. Ask the staff.'

export function describeWaiting(count: number): string {
  if (count === 0) return 'No one is waiting'
  return count === 1 ? '1 person is waiting' : `${count} people are waiting`
}

export function describeJoinError(error: unknown): string {
  if (error instanceof ConnectionError) {
    return 'No connection. Check your internet, then join again.'
  }
  if (error instanceof ApiError) {
    if (error.status === 404) return LINE_CLOSED
    if (error.status === 422) return 'This name does not work. Write it in another way.'
    if (error.status === 429) {
      const wait = error.retryAfter ? `${error.retryAfter} seconds` : 'a minute'
      return `Too many people joined from here at once. Wait ${wait}, then join again.`
    }
  }
  return 'You are not in the line yet. Wait a moment, then join again.'
}
