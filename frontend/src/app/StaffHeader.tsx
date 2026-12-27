import { NavLink } from 'react-router'
import { getBusinessPage } from '../api/business'
import { useAccount } from '../api/session'
import { usePolling } from '../api/usePolling'
import { Notice } from '../ui/Notice'
import { useLogOut } from './useLogOut'

const OWNER_LINKS = [
  { to: '/work', label: 'Line' },
  { to: '/setup', label: 'Setup' },
  { to: '/staff', label: 'Staff' },
]

export function StaffHeader() {
  const { business_id, role } = useAccount()
  const { data: business } = usePolling(business_id, () => getBusinessPage(business_id), {
    isFinal: ({ data }) => data !== null,
  })
  const { busy, failed, leave } = useLogOut()

  return (
    <>
      <header className="flex flex-wrap items-center gap-x-6 bg-floor px-5 pt-[calc(env(safe-area-inset-top)+0.5rem)] md:px-10 print:hidden">
        <p className="grow basis-40 py-2 text-lead font-strong md:grow-0 md:basis-auto">
          {business?.name}
        </p>
        <button
          type="button"
          aria-disabled={busy}
          onClick={leave}
          className="-me-2 min-h-11 shrink-0 px-2 text-quiet underline underline-offset-4 active:text-ink md:order-last md:ms-auto"
        >
          Log out
        </button>
        {role === 'owner' && (
          <nav aria-label="Main" className="-ms-3 basis-full md:basis-auto">
            <ul className="flex flex-wrap gap-x-2">
              {OWNER_LINKS.map(({ to, label }) => (
                <li key={to}>
                  <NavLink
                    to={to}
                    className="flex min-h-12 min-w-11 items-center border-b-4 border-transparent px-3 pt-1 text-quiet aria-[current=page]:border-ink aria-[current=page]:font-control aria-[current=page]:text-ink"
                  >
                    {label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
        )}
      </header>
      {failed && (
        <div className="px-5 pt-4 md:px-10">
          <Notice error>You are still logged in. Check your internet, then log out again.</Notice>
        </div>
      )}
    </>
  )
}
