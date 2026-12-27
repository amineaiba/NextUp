import type { CSSProperties } from 'react'

/** As big as its box allows. More digits make it smaller, so it never wraps. */
export function TicketNumber({ value }: { value: number }) {
  const digits = String(value).length
  return (
    <span className="@container block">
      <span
        style={{ '--digits': digits } as CSSProperties}
        className="-ms-[0.015em] block text-[length:min(calc(100cqi/(var(--digits)*0.64)),72cqi)] leading-[0.8] font-strong tracking-[-0.03em]"
      >
        {value}
      </span>
    </span>
  )
}
