import { request } from './client'

export interface Service {
  id: string
  name: string
}

export interface Counter {
  id: string
  label: string
  is_active: boolean
  held_by: { id: string; name: string } | null
}

export function listServices(): Promise<Service[]> {
  return request('/services')
}

export function listCounters(serviceId: string): Promise<Counter[]> {
  return request(`/services/${encodeURIComponent(serviceId)}/counters`)
}
