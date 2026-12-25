import { useState } from 'react'
import { useSearchParams } from 'react-router'
import type { OpenService } from '../../api/business'

/** The service in the address. It stays known after its line closes, so the form can stay. */
export function useChosenService(services: OpenService[] | undefined) {
  const [params] = useSearchParams()
  const chosenId = params.get('service')
  const open = services?.find((service) => service.id === chosenId)
  const [lastSeen, setLastSeen] = useState<OpenService | null>(null)
  if (open && open !== lastSeen) setLastSeen(open)

  const service = open ?? (lastSeen?.id === chosenId ? lastSeen : null)
  return { service, isOpen: open !== undefined }
}
