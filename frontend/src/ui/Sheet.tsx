import { type ReactNode, useEffect, useId, useRef } from 'react'

interface SheetProps {
  open: boolean
  /** The person wants to close it. It closes when `open` changes. */
  onClose: () => void
  title: string
  children: ReactNode
}

/** Comes up from the bottom, over the page. Escape and a tap beside it ask to close it. */
export function Sheet({ open, onClose, title, children }: SheetProps) {
  const dialog = useRef<HTMLDialogElement>(null)
  const heading = useRef<HTMLHeadingElement>(null)
  const pressedBeside = useRef(false)
  const titleId = useId()

  useEffect(() => {
    if (!open) {
      dialog.current?.close()
    } else if (!dialog.current?.open) {
      dialog.current?.showModal()
      // The question first. The browser would pick the first button.
      heading.current?.focus()
    }
  }, [open])

  return (
    <dialog
      ref={dialog}
      aria-labelledby={titleId}
      onCancel={(event) => {
        event.preventDefault()
        onClose()
      }}
      onClose={(event) => {
        // The browser can refuse to be stopped at a second Escape. The parent still decides.
        if (!open || event.currentTarget.open) return
        event.currentTarget.showModal()
        onClose()
      }}
      onPointerDown={(event) => {
        pressedBeside.current = event.target === event.currentTarget
      }}
      onClick={(event) => {
        // Both ends of the press, so selecting text past the edge does not close it.
        if (pressedBeside.current && event.target === event.currentTarget) onClose()
      }}
      className="mt-auto w-full max-w-none overscroll-contain rounded-t-sheet bg-paper text-ink transition-transform duration-200 ease-out backdrop:bg-ink/50 md:ms-10 md:max-w-107 starting:open:translate-y-full"
    >
      <div className="px-5 pt-8 pb-[max(1.25rem,env(safe-area-inset-bottom))]">
        <h2 ref={heading} id={titleId} tabIndex={-1} className="text-title font-strong outline-none">
          {title}
        </h2>
        {children}
      </div>
    </dialog>
  )
}
