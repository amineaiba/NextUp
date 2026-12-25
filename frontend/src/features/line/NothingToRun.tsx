import type { ReactNode } from 'react'
import { Link } from 'react-router'
import { useAccount } from '../../api/session'
import type { Service } from '../../api/services'
import { ButtonLink } from '../../ui/Button'

interface NothingToRunProps {
  /** The service without a counter, or nothing when there is no service at all. */
  service: Service | undefined
  hasOthers: boolean
  notices: ReactNode
}

export function NothingToRun({ service, hasOthers, notices }: NothingToRunProps) {
  const isOwner = useAccount().role === 'owner'
  const missing = service ? 'counter' : 'service'
  const orTurnOn = service ? ', or turn one on' : ''

  return (
    <div className="max-w-107">
      <h1 className="text-headline font-strong">
        {service ? <>No counter for {service.name}</> : 'No services yet'}
      </h1>
      <p className="mt-4 mb-6 text-lead">
        {isOwner
          ? `Add a ${missing} in setup${orTurnOn}. Then come back here to run the line.`
          : `Ask the owner to add a ${missing}${orTurnOn}. This page then lets you run the line.`}
      </p>
      <div className="mb-6 space-y-2 empty:hidden">{notices}</div>
      {isOwner && <ButtonLink to="/setup">Go to setup</ButtonLink>}
      {hasOthers && <OtherService />}
    </div>
  )
}

export function OtherService() {
  return (
    <Link
      to="?service="
      className="-ms-2 inline-flex min-h-11 items-center px-2 underline underline-offset-4"
    >
      Choose another service
    </Link>
  )
}
