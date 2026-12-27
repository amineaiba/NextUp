import { vi } from 'vitest'

interface Sent {
  method: string
  path: string
  body: unknown
}

type Answer = { status?: number; body?: unknown; headers?: Record<string, string> } | 'offline'

/** Stands in for the API at `fetch`. Answers can change while a test runs. */
export function fakeServer(answers: Record<string, Answer | Promise<Answer>>) {
  const sent: Sent[] = []

  vi.stubGlobal('fetch', async (url: string, init: RequestInit = {}) => {
    const method = init.method ?? 'GET'
    const path = url.replace(/^\/api/, '')
    sent.push({ method, path, body: init.body ? JSON.parse(String(init.body)) : undefined })

    const answer = await answers[`${method} ${path}`]
    if (!answer) throw new Error(`No fake answer for ${method} ${path}`)
    if (answer === 'offline') throw new TypeError('Failed to fetch')
    return new Response(JSON.stringify(answer.body === undefined ? {} : answer.body), {
      status: answer.status ?? 200,
      headers: answer.headers,
    })
  })

  return {
    answers,
    count: (request: string) => sent.filter((s) => `${s.method} ${s.path}` === request).length,
    bodyOf: (request: string) => sent.find((s) => `${s.method} ${s.path}` === request)?.body,
  }
}
