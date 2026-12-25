import { ApiError, request } from './client'
import type { NamedEntry } from './counters'

export interface Queue {
  id: string
  service_id: string
  status: 'open' | 'stopped' | 'ended'
}

export interface BoardEntry extends NamedEntry {
  no_show_count: number
  counter_label: string | null
  called_at: string | null
}

function post<T>(path: string, body?: unknown): Promise<T> {
  return request(path, { method: 'POST', body })
}

/** The open or stopped queue, or null when the service has none now. */
export async function getLiveQueue(serviceId: string): Promise<Queue | null> {
  try {
    return await request<Queue>(`/services/${encodeURIComponent(serviceId)}/queue`)
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return null
    throw error
  }
}

export function openQueue(serviceId: string): Promise<Queue> {
  return post(`/services/${encodeURIComponent(serviceId)}/queue`)
}

export function changeQueue(queueId: string, action: 'stop' | 'reopen' | 'end'): Promise<Queue> {
  return post(`/queues/${encodeURIComponent(queueId)}/${action}`)
}

/** Called clients, then those waiting in calling order, then those out for no-shows. */
export function getBoard(queueId: string): Promise<BoardEntry[]> {
  return request(`/queues/${encodeURIComponent(queueId)}/entries`)
}

export function addEntry(queueId: string, name: string): Promise<NamedEntry> {
  return post(`/queues/${encodeURIComponent(queueId)}/entries`, { name })
}

export function removeEntry(entryId: string): Promise<NamedEntry> {
  return post(`/entries/${encodeURIComponent(entryId)}/remove`)
}
