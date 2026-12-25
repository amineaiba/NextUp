const TIMEOUT_MS = 15_000

/** The server answered, and the answer is no. */
export class ApiError extends Error {
  readonly status: number
  readonly detail: string | null
  /** Seconds to wait, from a 429. */
  readonly retryAfter: number | null
  /** Names of the fields the server refused, from a 422. */
  readonly invalidFields: string[]

  constructor(
    status: number,
    detail: string | null,
    retryAfter: number | null,
    invalidFields: string[] = [],
  ) {
    super(detail ?? `HTTP ${status}`)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
    this.retryAfter = retryAfter
    this.invalidFields = invalidFields
  }
}

/** No usable answer: offline, too slow, or cut off. */
export class ConnectionError extends Error {
  constructor(cause: unknown) {
    super('No connection', { cause })
    this.name = 'ConnectionError'
  }
}

let tellNotLoggedIn = () => {}

/** Hear about every 401. Returns the function that stops it. */
export function onNotLoggedIn(listener: () => void): () => void {
  tellNotLoggedIn = listener
  return () => {
    tellNotLoggedIn = () => {}
  }
}

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  body?: unknown
}

export async function request<T>(
  path: string,
  { method = 'GET', body }: RequestOptions = {},
): Promise<T> {
  try {
    const response = await fetch(`/api${path}`, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: AbortSignal.timeout(TIMEOUT_MS),
    })
    if (!response.ok) throw await toApiError(response)
    if (response.status === 204) return undefined as T
    return (await response.json()) as T
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) tellNotLoggedIn()
    throw error instanceof ApiError ? error : new ConnectionError(error)
  }
}

/** The thing behind this address does not exist (404), or its ID is malformed (422). */
export function isUnknown(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 404 || error.status === 422)
}

async function toApiError(response: Response): Promise<ApiError> {
  const body = await response.json().catch(() => null)
  const detail = typeof body?.detail === 'string' ? body.detail : null
  const retryAfter = Number(response.headers.get('Retry-After'))
  const refused: { loc: unknown[] }[] = Array.isArray(body?.detail) ? body.detail : []
  return new ApiError(
    response.status,
    detail,
    retryAfter > 0 ? retryAfter : null,
    refused.map(({ loc }) => String(loc.at(-1))),
  )
}
