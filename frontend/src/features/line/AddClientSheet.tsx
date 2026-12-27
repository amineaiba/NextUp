import { type FormEvent, useEffect, useRef, useState } from 'react'
import { ApiError } from '../../api/client'
import type { NamedEntry } from '../../api/counters'
import { addEntry } from '../../api/queues'
import { Button } from '../../ui/Button'
import { Notice } from '../../ui/Notice'
import { Sheet } from '../../ui/Sheet'
import { TextField } from '../../ui/TextField'
import { TicketNumber } from '../../ui/TicketNumber'
import { describeProblem } from './words'

const NO_NEW_CLIENTS = 'The line takes no new clients now.'

interface AddClientSheetProps {
  open: boolean
  queueId: string | undefined
  /** The client just added, to tell them their number. */
  added: NamedEntry | null
  onAdded: (entry: NamedEntry) => void
  onUnsure: () => void
  onClose: () => void
}

export function AddClientSheet(props: AddClientSheetProps) {
  const { open, queueId, added, onAdded, onUnsure, onClose } = props
  const [busy, setBusy] = useState(false)
  const [nameError, setNameError] = useState<string | null>(null)
  const [problem, setProblem] = useState<string | null>(null)
  const form = useRef<HTMLFormElement>(null)
  const close = () => !busy && onClose()

  // After the sheet took the focus: the name is the only thing to do here.
  useEffect(() => {
    setNameError(null)
    setProblem(null)
    if (open) form.current?.querySelector('input')?.focus()
  }, [open])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    const name = String(new FormData(event.currentTarget).get('client')).trim()
    setNameError(name ? null : 'Write a name to call out.')
    setProblem(null)
    if (!name) return
    if (!queueId) return setProblem(NO_NEW_CLIENTS)
    setBusy(true)
    try {
      onAdded(await addEntry(queueId, name))
    } catch (error) {
      const status = error instanceof ApiError ? error.status : null
      if (status === 422) setNameError('This name does not work. Write it in another way.')
      else setProblem(status === 409 ? NO_NEW_CLIENTS : describeProblem(error))
      if (status !== 422) onUnsure()
    } finally {
      setBusy(false)
    }
  }

  return (
    <Sheet
      open={open}
      onClose={close}
      title={added ? `Tell ${added.name} their number` : 'Add a client'}
    >
      {open && added && (
        <>
          <p className="my-8 max-w-60">
            <TicketNumber value={added.ticket_number} />
          </p>
          <Button onClick={onClose}>Done</Button>
        </>
      )}
      {open && !added && (
        <form ref={form} onSubmit={submit} noValidate className="mt-6 space-y-2">
          <div className="mb-6">
            <TextField
              label="Name"
              name="client"
              autoComplete="off"
              autoCapitalize="words"
              enterKeyHint="done"
              maxLength={80}
              error={nameError}
            />
          </div>
          {problem && <Notice error>{problem}</Notice>}
          <Button type="submit" busy={busy}>
            Add to the line
          </Button>
          <Button look="secondary" busy={busy} onClick={close}>
            Close
          </Button>
        </form>
      )}
    </Sheet>
  )
}
