import { type ReactNode, useEffect, useLayoutEffect, useRef } from 'react'

interface PageProps {
  children: ReactNode
  /** The main action. On a phone it stays at the bottom of the screen. */
  action?: ReactNode
  /** `signal` turns the whole screen yellow: this number is being called now.
   * The yellow rises only when an open page changes, not on first load. */
  tone?: 'paper' | 'signal'
}

/** One phone-width screen. On a wide screen it keeps to the left third. */
export function Page({ children, action, tone = 'paper' }: PageProps) {
  const main = useRef<HTMLElement>(null)
  const lastTone = useRef(tone)

  // A change of screen removes the focused element. Give the focus to the new screen.
  useEffect(() => {
    if (document.activeElement === document.body) main.current?.focus({ preventScroll: true })
  }, [])

  useLayoutEffect(() => {
    const root = document.documentElement
    root.dataset.tone = tone
    document
      .querySelector('meta[name="theme-color"]')
      ?.setAttribute('content', getComputedStyle(root).backgroundColor)
    // After reading the color above, because the rise starts from paper.
    root.toggleAttribute('data-rising', tone === 'signal' && lastTone.current === 'paper')
    lastTone.current = tone
  }, [tone])

  return (
    <div className="flex min-h-dvh max-w-107 flex-col pt-[env(safe-area-inset-top)] md:ms-10 md:pt-10">
      <main ref={main} tabIndex={-1} className="grow px-5 pt-8 pb-6 outline-none md:grow-0">
        {children}
      </main>
      <div
        className={`sticky bottom-0 space-y-2 px-5 pt-2 pb-[max(1.25rem,env(safe-area-inset-bottom))] empty:hidden ${tone === 'signal' ? 'bg-signal' : 'bg-paper'}`}
      >
        {action}
      </div>
    </div>
  )
}
