import type { ComponentProps } from 'react'

interface TextButtonProps extends ComponentProps<'button'> {
  busy?: boolean
}

/** A small action inside a row or a section. The main action is a `Button`. */
export function TextButton({ busy = false, onClick, ...rest }: TextButtonProps) {
  return (
    <button
      {...rest}
      type="button"
      aria-busy={busy}
      aria-disabled={busy}
      onClick={(event) => (busy ? event.preventDefault() : onClick?.(event))}
      className="min-h-11 min-w-11 shrink-0 px-2 underline underline-offset-4 active:text-quiet aria-busy:text-quiet"
    />
  )
}
