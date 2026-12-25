import { ApiError, request } from './client'
import type { Entry } from './entries'
import type { Counter } from './services'

/** An entry as staff see it: with the name to call out loud. */
export interface NamedEntry extends Entry {
  name: string
}

export interface CurrentClient extends NamedEntry {
  no_show_count: number
  called_at: string
}

function post<T>(counterId: string, action: string, body: unknown): Promise<T> {
  return request(`/counters/${encodeURIComponent(counterId)}/${action}`, { method: 'POST', body })
}

export function holdCounter(counterId: string, takeOver: boolean): Promise<Counter> {
  return post(counterId, 'hold', { take_over: takeOver })
}

/** Someone took this counter over, turned it off, or the same person left it elsewhere. */
export function isNotHeld(error: unknown): boolean {
  return error instanceof ApiError && error.status === 403
}

export function getCurrent(counterId: string): Promise<CurrentClient | null> {
  return request(`/counters/${encodeURIComponent(counterId)}/current`)
}

/**
 * `finishes` is the client the staff member saw at the counter, or null. When it is not true
 * any more, the server changes nothing. Both calls answer with the client now at the counter.
 */
export function callNext(counterId: string, finishes: string | null): Promise<NamedEntry | null> {
  return post(counterId, 'next', { finishes })
}

export function callClient(
  counterId: string,
  entryId: string,
  finishes: string | null,
): Promise<NamedEntry | null> {
  return post(counterId, 'call', { entry_id: entryId, finishes })
}

export function markNoShow(counterId: string, entryId: string): Promise<NamedEntry> {
  return post(counterId, 'no-show', { entry_id: entryId })
}

export function putBack(counterId: string, entryId: string): Promise<NamedEntry> {
  return post(counterId, 'put-back', { entry_id: entryId })
}
