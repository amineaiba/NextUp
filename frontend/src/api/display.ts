import { request } from './client'

export interface DisplayCall {
  ticket_number: number
  counter_label: string
  called_at: string
}

export interface DisplayQueue {
  id: string
  service_name: string
  waiting: number
  /** The latest call first. */
  called: DisplayCall[]
}

export interface Display {
  name: string
  queues: DisplayQueue[]
}

export function getDisplay(businessId: string): Promise<Display> {
  return request(`/public/businesses/${encodeURIComponent(businessId)}/display`)
}
