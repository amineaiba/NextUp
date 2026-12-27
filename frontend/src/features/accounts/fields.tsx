import { useState } from 'react'
import { TextField } from '../../ui/TextField'
import { MIN_PASSWORD } from './words'

interface FieldProps {
  error: string | undefined
}

export function NameField({ error }: FieldProps) {
  return (
    <TextField
      label="Your name"
      name="name"
      autoComplete="name"
      autoCapitalize="words"
      enterKeyHint="next"
      maxLength={80}
      error={error}
    />
  )
}

export function EmailField({ error }: FieldProps) {
  return (
    <TextField
      label="Email"
      name="email"
      type="email"
      // Password managers save the email as the username.
      autoComplete="username"
      autoCapitalize="none"
      enterKeyHint="next"
      error={error}
    />
  )
}

export function PasswordField({ error, isNew = false }: FieldProps & { isNew?: boolean }) {
  const [shown, setShown] = useState(false)
  return (
    <div>
      <TextField
        label="Password"
        hint={isNew ? `At least ${MIN_PASSWORD} characters.` : undefined}
        name="password"
        type={shown ? 'text' : 'password'}
        autoComplete={isNew ? 'new-password' : 'current-password'}
        autoCapitalize="none"
        autoCorrect="off"
        spellCheck={false}
        enterKeyHint="go"
        error={error}
      />
      <label className="mt-1 inline-flex min-h-11 items-center gap-3 pe-2">
        <input
          type="checkbox"
          checked={shown}
          onChange={(event) => setShown(event.target.checked)}
          className="size-6 shrink-0 accent-ink"
        />
        Show password
      </label>
    </div>
  )
}
