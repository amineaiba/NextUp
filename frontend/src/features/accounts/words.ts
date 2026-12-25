import { ApiError, ConnectionError } from '../../api/client'

export type Field = 'business_name' | 'name' | 'email' | 'password'

export interface Problem {
  fields: Partial<Record<Field, string>>
  /** Not about one field. */
  form: string | null
}

export const MIN_PASSWORD = 8

const MISSING: Record<Field, string> = {
  business_name: 'Write the name of your business.',
  name: 'Write your name.',
  email: 'Write your email.',
  password: 'Write your password.',
}

const REFUSED: Record<Field, string> = {
  business_name: 'This name does not work. Write it in another way.',
  name: 'This name does not work. Write it in another way.',
  email: 'This email does not work. Check how it is written.',
  password: `Use ${MIN_PASSWORD} to 128 characters.`,
}

export function describeMissing(field: Field): string {
  return MISSING[field]
}

export const PASSWORD_TOO_SHORT = `This is too short. Use at least ${MIN_PASSWORD} characters.`

export function describeProblem(error: unknown, fields: readonly Field[]): Problem {
  if (error instanceof ApiError) {
    const refused = fields.filter((field) => error.invalidFields.includes(field))
    if (refused.length > 0) {
      return {
        fields: Object.fromEntries(refused.map((field) => [field, REFUSED[field]])),
        form: null,
      }
    }
    if (error.status === 409) {
      const email = 'This email already has an account. Log in, or use another email.'
      return { fields: { email }, form: null }
    }
  }
  return { fields: {}, form: describeFormProblem(error) }
}

function describeFormProblem(error: unknown): string {
  if (error instanceof ConnectionError) {
    return 'No connection. Check your internet, then try again.'
  }
  if (error instanceof ApiError) {
    if (error.status === 401) return 'Wrong email or password. Check both, then try again.'
    if (error.status === 429) {
      return `Too many tries. Wait ${describeWait(error.retryAfter)}, then try again.`
    }
  }
  return 'NextUp has a problem right now. Wait a moment, then try again.'
}

function describeWait(seconds: number | null): string {
  if (seconds === null) return 'a few minutes'
  const minutes = Math.ceil(seconds / 60)
  return minutes === 1 ? '1 minute' : `${minutes} minutes`
}
