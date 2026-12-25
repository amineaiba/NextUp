import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { Link } from 'react-router'

const SHAPE =
  'flex min-h-14 w-full items-center justify-center rounded-control px-5 py-3 text-center text-lead font-control transition-opacity duration-150 active:opacity-70 aria-busy:cursor-progress aria-busy:opacity-70'

const LOOKS = {
  primary: 'bg-ink text-paper',
  secondary: 'bg-floor text-ink',
  danger: 'bg-floor text-danger',
}

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  look?: keyof typeof LOOKS
  /** The action is running: more taps do nothing, and the button keeps its focus. */
  busy?: boolean
}

export function Button({
  look = 'primary',
  busy = false,
  type = 'button',
  onClick,
  ...rest
}: ButtonProps) {
  return (
    <button
      {...rest}
      type={type}
      aria-busy={busy}
      aria-disabled={busy}
      onClick={(event) => (busy ? event.preventDefault() : onClick?.(event))}
      className={`${SHAPE} ${LOOKS[look]}`}
    />
  )
}

/** Looks like the main button, but goes to another address. */
export function ButtonLink({ to, children }: { to: string; children: ReactNode }) {
  return (
    <Link to={to} className={`${SHAPE} ${LOOKS.primary}`}>
      {children}
    </Link>
  )
}
