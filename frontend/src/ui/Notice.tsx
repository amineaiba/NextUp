import type { ReactNode } from 'react'

/** A message that is not about one field. An error is also read out at once. */
export function Notice({ error = false, children }: { error?: boolean; children: ReactNode }) {
  return (
    <p
      role={error ? 'alert' : undefined}
      className={`rounded-control bg-floor px-4 py-3 ${error ? 'font-control text-danger' : ''}`}
    >
      {children}
    </p>
  )
}

/** Stays on screen while polling fails, next to the last data that came in. */
export function StaleNotice({ updatedAt }: { updatedAt: number | null }) {
  if (updatedAt === null) return null
  const time = new Date(updatedAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  return <Notice>Not updated since {time}. Check your internet connection.</Notice>
}
