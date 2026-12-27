import { Button } from '../../ui/Button'
import { TextField } from '../../ui/TextField'
import { type NameFormOptions, useNameForm } from './useNameForm'

interface NameFormProps extends NameFormOptions {
  label: string
  button: string
  current?: string
  onCancel: () => void
}

/** Adds or renames in place. It opens on a tap, so the field takes the focus. */
export function NameForm({ label, button, current, onCancel, ...options }: NameFormProps) {
  const { busy, formProps, fieldProps } = useNameForm(options, current)

  function cancel() {
    // The name may be saved already, so do not hide the answer.
    if (!busy) onCancel()
  }

  return (
    <form
      {...formProps}
      onKeyDown={(event) => event.key === 'Escape' && cancel()}
      className="max-w-107 py-2 [&_input]:scroll-mb-40"
    >
      <TextField {...fieldProps} label={label} autoFocus />
      <div className="mt-4 grid grid-cols-[repeat(auto-fit,minmax(8rem,1fr))] gap-2">
        <Button look="secondary" busy={busy} onClick={cancel}>
          Cancel
        </Button>
        <Button type="submit" busy={busy}>
          {button}
        </Button>
      </div>
    </form>
  )
}
