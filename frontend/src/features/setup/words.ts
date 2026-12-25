import { ApiError, ConnectionError } from '../../api/client'

export const MAX_NAME = 80

/** What is wrong with a typed name, or null. The server also accepts a name used twice. */
export function findNameMistake(name: string, taken: string[], thing: string): string | null {
  if (!name) return `Write a name for the ${thing}.`
  if ([...name].length > MAX_NAME) return `This name is too long. Use ${MAX_NAME} characters or fewer.`
  const same = (other: string) => other.toLocaleLowerCase() === name.toLocaleLowerCase()
  return taken.some(same) ? `You already have a ${thing} with this name. Choose another one.` : null
}

export function describeSaveError(error: unknown): string {
  if (error instanceof ConnectionError) {
    return 'No connection. Check your internet, then try again.'
  }
  if (error instanceof ApiError && error.status === 422) {
    return 'This name does not work. Write it in another way.'
  }
  return 'This was not saved. Wait a moment, then try again.'
}
