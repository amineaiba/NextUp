import { expect, test } from 'vitest'
import { safeReturnPath } from './returnPath'

test.each(['/setup', '/work?service=s1'])('%s is inside the app', (path) => {
  expect(safeReturnPath(path)).toBe(path)
})

test.each([
  null,
  '',
  'setup',
  'https://evil.com',
  '//evil.com',
  '/\\evil.com',
  '/\t/evil.com',
  '/.//evil.com',
  '//',
  'javascript:alert(1)',
])('%j goes to the line screen', (path) => {
  expect(safeReturnPath(path)).toBe('/work')
})
