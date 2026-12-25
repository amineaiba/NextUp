import { type FormEvent, useId, useRef, useState } from 'react'
import { describeSaveError, findNameMistake } from './words'

export interface NameFormOptions {
  thing: 'service' | 'counter'
  /** The names this one must differ from. */
  taken: string[]
  save: (name: string) => Promise<void>
  onSaved?: () => void
}

export function useNameForm({ thing, taken, save, onSaved }: NameFormOptions, current = '') {
  const id = useId()
  const form = useRef<HTMLFormElement>(null)
  const [name, setName] = useState(current)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  function show(problem: string) {
    setError(problem)
    form.current?.querySelector('input')?.focus()
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    if (busy) return
    const typed = name.trim()
    const mistake = findNameMistake(typed, taken, thing)
    if (mistake) {
      show(mistake)
      return
    }
    setBusy(true)
    setError(null)
    try {
      if (typed !== current) await save(typed)
      onSaved?.()
    } catch (failure) {
      show(describeSaveError(failure))
    } finally {
      setBusy(false)
    }
  }

  function onChange(typed: string) {
    setName(typed)
    setError(null)
  }

  return {
    busy,
    formProps: { id, ref: form, onSubmit, noValidate: true },
    fieldProps: {
      name: 'name',
      value: name,
      onChange: (event: { target: HTMLInputElement }) => onChange(event.target.value),
      error,
      autoComplete: 'off',
      autoCapitalize: 'sentences',
      enterKeyHint: 'done' as const,
    },
  }
}
