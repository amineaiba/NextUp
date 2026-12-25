import { act, renderHook } from '@testing-library/react'
import { beforeEach, expect, test, vi } from 'vitest'
import { usePolling } from './usePolling'

const pass = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))

function setHidden(hidden: boolean) {
  vi.spyOn(document, 'hidden', 'get').mockReturnValue(hidden)
  document.dispatchEvent(new Event('visibilitychange'))
}

beforeEach(() => {
  vi.useFakeTimers()
  vi.restoreAllMocks()
})

test('asks every 10 seconds, and keeps the last data with its time on failure', async () => {
  const load = vi.fn().mockResolvedValue('first')
  const { result } = renderHook(() => usePolling('a', load))
  await pass(0)
  const { updatedAt } = result.current
  expect(result.current).toMatchObject({ data: 'first', error: null })

  load.mockRejectedValue(new Error('offline'))
  await pass(10_000)
  expect(load).toHaveBeenCalledTimes(2)
  expect(result.current).toMatchObject({ data: 'first', error: expect.any(Error), updatedAt })
})

test('stops while the tab is hidden and asks at once when it is back', async () => {
  const load = vi.fn().mockResolvedValue('data')
  renderHook(() => usePolling('a', load))
  await pass(0)

  setHidden(true)
  await pass(60_000)
  expect(load).toHaveBeenCalledTimes(1)

  setHidden(false)
  await pass(0)
  expect(load).toHaveBeenCalledTimes(2)
})

test('a refresh waits for the running request and drops its older answer', async () => {
  const answers: ((value: string) => void)[] = []
  const load = vi.fn(() => new Promise<string>((resolve) => answers.push(resolve)))
  const { result } = renderHook(() => usePolling('a', load))

  act(() => result.current.refresh())
  await pass(30_000)
  expect(load).toHaveBeenCalledTimes(1)

  answers[0]?.('old')
  await pass(0)
  expect(load).toHaveBeenCalledTimes(2)
  expect(result.current.data).toBeNull()

  answers[1]?.('new')
  await pass(0)
  expect(result.current.data).toBe('new')
})

test('stops after a final answer', async () => {
  const load = vi.fn().mockResolvedValue('done')
  renderHook(() => usePolling('a', load, { isFinal: ({ data }) => data === 'done' }))
  await pass(60_000)
  expect(load).toHaveBeenCalledTimes(1)
})

test('a new key drops the old data and ignores its late answer', async () => {
  const answers: Record<string, (value: string) => void> = {}
  const { result, rerender } = renderHook(
    ({ id }) => usePolling(id, () => new Promise<string>((resolve) => (answers[id] = resolve))),
    { initialProps: { id: 'a' } },
  )
  rerender({ id: 'b' })
  answers.a?.('late')
  await pass(0)
  expect(result.current.data).toBeNull()

  answers.b?.('b data')
  await pass(0)
  expect(result.current.data).toBe('b data')
})
