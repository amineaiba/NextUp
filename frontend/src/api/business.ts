import { request } from './client'

export interface OpenService {
  id: string
  name: string
  queue_id: string
  waiting: number
}

export interface BusinessPage {
  name: string
  services: OpenService[]
}

export function getBusinessPage(businessId: string): Promise<BusinessPage> {
  return request(`/public/businesses/${encodeURIComponent(businessId)}`)
}
