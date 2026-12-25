import { Link } from 'react-router'
import type { OpenService } from '../../api/business'
import { StaleNotice } from '../../ui/Notice'
import { Page } from '../../ui/Page'

interface ServiceListProps {
  businessName: string
  services: OpenService[]
  staleSince: number | null
}

export function ServiceList({ businessName, services, staleSince }: ServiceListProps) {
  return (
    <Page>
      <h1 className="text-headline font-strong">{businessName}</h1>
      <p className="mt-4 mb-6 text-lead">Choose the line you want to join.</p>
      <ul className="-mx-5 space-y-0.5">
        {services.map((service) => (
          <li key={service.id}>
            <Link
              to={`?service=${service.id}`}
              className="flex min-h-20 items-center justify-between gap-5 bg-floor px-5 py-4 -outline-offset-3 active:bg-ink active:text-paper"
            >
              <span className="text-lead font-control">{service.name}</span>{' '}
              <span className="shrink-0 text-end">
                <span className="block text-title font-strong">{service.waiting}</span>{' '}
                waiting
              </span>
            </Link>
          </li>
        ))}
      </ul>
      <div className="mt-6">
        <StaleNotice updatedAt={staleSince} />
      </div>
    </Page>
  )
}
