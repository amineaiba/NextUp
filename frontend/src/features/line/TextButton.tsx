import type { ReactNode } from 'react'

/** For what staff do now and then, next to a heading. */
export function TextButton({ onClick, children }: { onClick: () => void; children: ReactNode }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="-mx-2 min-h-11 shrink-0 px-2 font-control underline underline-offset-4 active:opacity-70"
    >
      {children}
    </button>
  )
}
