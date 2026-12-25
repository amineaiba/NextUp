import { type InputHTMLAttributes, useId } from 'react'

interface TextFieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string
  hint?: string
  error?: string | null
}

export function TextField({ label, hint, error, ...input }: TextFieldProps) {
  const id = useId()
  const describedBy = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(' ')

  return (
    <div>
      <label htmlFor={id} className="block text-lead font-control">
        {label}
      </label>
      {hint && (
        <p id={`${id}-hint`} className="text-quiet">
          {hint}
        </p>
      )}
      <input
        {...input}
        id={id}
        aria-invalid={Boolean(error)}
        aria-describedby={describedBy || undefined}
        className="mt-3 block h-14 w-full rounded-control border border-edge bg-floor px-4 text-lead aria-invalid:border-2 aria-invalid:border-danger"
      />
      {error && (
        <p id={`${id}-error`} className="mt-2 font-control text-danger">
          {error}
        </p>
      )}
    </div>
  )
}
