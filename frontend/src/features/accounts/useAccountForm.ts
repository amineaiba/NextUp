import { type FormEvent, useId, useState } from 'react'
import type { Account } from '../../api/auth'
import { useSession } from '../../api/session'
import {
  describeMissing,
  describeProblem,
  type Field,
  MIN_PASSWORD,
  PASSWORD_TOO_SHORT,
  type Problem,
} from './words'

const NO_PROBLEM: Problem = { fields: {}, form: null }

interface AccountFormOptions<F extends Field> {
  /** In the order they are on screen. */
  fields: readonly F[]
  isNewAccount: boolean
  send: (values: Record<F, string>) => Promise<Account>
}

/** Checks and sends a form that ends in a session. The inputs keep their own values. */
export function useAccountForm<F extends Field>(options: AccountFormOptions<F>) {
  const { fields, isNewAccount, send } = options
  const { signIn } = useSession()
  const id = useId()
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(false)
  const [error, setError] = useState<unknown>(null)
  const [problem, setProblem] = useState(NO_PROBLEM)

  function show(form: HTMLFormElement, found: Problem) {
    setProblem(found)
    const first = fields.find((field) => found.fields[field])
    if (first) form.querySelector<HTMLInputElement>(`[name="${first}"]`)?.focus()
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    const form = event.currentTarget
    const data = new FormData(form)
    const values = Object.fromEntries(
      fields.map((field) => [field, String(data.get(field) ?? '')]),
    ) as Record<F, string>

    const mistakes = findMistakes(values, isNewAccount)
    if (Object.keys(mistakes).length > 0) {
      show(form, { fields: mistakes, form: null })
      return
    }
    setBusy(true)
    setProblem(NO_PROBLEM)
    try {
      signIn(await send(values))
      setDone(true)
    } catch (failure) {
      setError(failure)
      show(form, describeProblem(failure, fields))
      setBusy(false)
    }
  }

  function onInput(event: FormEvent<HTMLFormElement>) {
    const { name } = event.target as HTMLInputElement
    setProblem((last) => ({ ...last, fields: { ...last.fields, [name]: undefined } }))
  }

  return { formProps: { id, onSubmit, onInput, noValidate: true }, busy, done, error, problem }
}

function findMistakes(values: Partial<Record<Field, string>>, isNewAccount: boolean) {
  const mistakes: Problem['fields'] = {}
  for (const [field, value] of Object.entries(values) as [Field, string][]) {
    // Spaces are real characters in a password.
    if (!(field === 'password' ? value : value.trim())) mistakes[field] = describeMissing(field)
    else if (field === 'password' && isNewAccount && [...value].length < MIN_PASSWORD) {
      mistakes.password = PASSWORD_TOO_SHORT
    }
  }
  return mistakes
}
