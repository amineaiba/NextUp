import { useEffect, useRef } from 'react'
import { Outlet, useLocation } from 'react-router'
import { useSession } from '../api/session'
import { GoTo } from '../ui/GoTo'
import { StaffHeader } from './StaffHeader'

/** The guard and the frame of every staff screen. A screen renders only its content. */
export function StaffShell() {
  const { account, ended } = useSession()
  const { pathname, search } = useLocation()

  if (account) return <Frame />
  if (ended === 'logout') return <GoTo to="/login" />
  return <GoTo to={`/login?next=${encodeURIComponent(pathname + search)}`} />
}

function Frame() {
  const main = useRef<HTMLElement>(null)

  // Log in removed the focused element. Give the focus to the new screen.
  useEffect(() => {
    if (document.activeElement === document.body) main.current?.focus({ preventScroll: true })
  }, [])

  return (
    <div className="flex min-h-dvh flex-col">
      <StaffHeader />
      <main
        ref={main}
        tabIndex={-1}
        className="flex grow flex-col px-5 pt-8 pb-[max(1.25rem,env(safe-area-inset-bottom))] outline-none md:px-10 print:p-0"
      >
        <Outlet />
      </main>
    </div>
  )
}
