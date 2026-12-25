import { ConnectionError } from '../../api/client'

export function describeProblem(error: unknown): string {
  return error instanceof ConnectionError
    ? 'No connection. Check your internet, then try again.'
    : 'This did not work. Wait a moment, then try again.'
}
