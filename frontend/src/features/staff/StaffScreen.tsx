import { useEffect, useRef, useState } from 'react'
import type { Account } from '../../api/auth'
import { useAccount } from '../../api/session'
import { listStaff } from '../../api/staff'
import { useEditablePolling } from '../../api/useEditablePolling'
import { LoadState } from '../../ui/LoadState'
import { StaleNotice } from '../../ui/Notice'
import { InviteSection } from './InviteSection'
import { PersonRow } from './PersonRow'

export function StaffScreen() {
  const owner = useAccount()
  const heading = useRef<HTMLHeadingElement>(null)
  const [removed, setRemoved] = useState<Account | null>(null)
  const { data: staff, error, updatedAt, refresh, edit } = useEditablePolling('staff', listStaff)

  function onRemoved(person: Account) {
    edit((people) => people.filter(({ id }) => id !== person.id))
    setRemoved(person)
  }

  // The row took the focused button with it. Only now, because the open sheet blocks the page.
  useEffect(() => {
    if (removed) heading.current?.focus()
  }, [removed])

  return (
    <>
      <h1 ref={heading} tabIndex={-1} className="mb-6 text-headline font-strong outline-none">
        Staff
      </h1>
      <p role="status" className="sr-only">
        {removed && `${removed.name} was removed.`}
      </p>
      {!staff ? (
        <LoadState error={error} onRetry={refresh} />
      ) : (
        <div className="flex grow flex-col lg:grid lg:grow-0 lg:grid-cols-[minmax(0,1fr)_minmax(0,24rem)] lg:items-start lg:gap-16">
          <div>
            {error !== null && (
              <div className="mb-6 max-w-107">
                <StaleNotice updatedAt={updatedAt} />
              </div>
            )}
            <ul className="-mx-5 space-y-0.5 md:mx-0">
              <PersonRow person={owner} />
              {staff.map((person) => (
                <PersonRow key={person.id} person={person} onRemoved={() => onRemoved(person)} />
              ))}
            </ul>
            {staff.length === 0 && (
              <p className="mt-4">Only you can call clients now. Invite the people who help you.</p>
            )}
          </div>
          <InviteSection />
        </div>
      )}
    </>
  )
}
