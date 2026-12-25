import type { ReactNode } from 'react'
import { Link } from 'react-router'
import type { Service } from '../../api/services'

interface ServiceChoiceProps {
  services: Service[]
  notices: ReactNode
}

export function ServiceChoice({ services, notices }: ServiceChoiceProps) {
  return (
    <div className="max-w-107">
      <h1 className="text-headline font-strong">Choose a service</h1>
      <div className="mt-6 space-y-2">{notices}</div>
      <ul className="-mx-5 mt-6 space-y-0.5 md:mx-0">
        {services.map(({ id, name }) => (
          <li key={id}>
            <Link
              to={`?service=${id}`}
              className="flex min-h-18 items-center bg-floor px-5 py-4 text-lead font-control -outline-offset-3 active:bg-ink active:text-paper"
            >
              {name}
            </Link>
          </li>
        ))}
      </ul>
    </div>
  )
}
