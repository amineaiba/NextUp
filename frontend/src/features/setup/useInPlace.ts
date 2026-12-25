import { useEffect, useRef, useState } from 'react'

/** A form that takes the place of the button that opened it, and gives the focus back. */
export function useInPlace() {
  const [open, setOpen] = useState(false)
  const opener = useRef<HTMLButtonElement>(null)
  const wasOpen = useRef(false)

  useEffect(() => {
    if (wasOpen.current && !open) opener.current?.focus()
    wasOpen.current = open
  }, [open])

  return { open, opener, show: () => setOpen(true), hide: () => setOpen(false) }
}
