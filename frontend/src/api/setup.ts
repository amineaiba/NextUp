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

export interface ServiceSetup extends Service {
  counters: Counter[]
}

/** Every service with its counters. */
export async function getSetup(): Promise<ServiceSetup[]> {
  const services = await request<Service[]>('/services')
  return Promise.all(
    services.map(async (service) => ({
      ...service,
      counters: await request<Counter[]>(`/services/${service.id}/counters`),
    })),
  )
}

export function createService(name: string): Promise<Service> {
  return request('/services', { method: 'POST', body: { name } })
}

export function renameService(serviceId: string, name: string): Promise<Service> {
  return request(`/services/${serviceId}`, { method: 'PATCH', body: { name } })
}

export function createCounter(serviceId: string, label: string): Promise<Counter> {
  return request(`/services/${serviceId}/counters`, { method: 'POST', body: { label } })
}

export function updateCounter(
  counterId: string,
  body: { label: string } | { is_active: boolean },
): Promise<Counter> {
  return request(`/counters/${counterId}`, { method: 'PATCH', body })
}
