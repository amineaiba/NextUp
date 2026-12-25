import { expect, test } from 'vitest'
import { forgetEntry, readSavedEntry, saveEntry } from './savedEntry'

test('forgetting an older entry keeps the newer one', () => {
  saveEntry('b1', 'a')
  saveEntry('b1', 'b')
  forgetEntry('b1', 'a')
  expect(readSavedEntry('b1')).toBe('b')

  forgetEntry('b1', 'b')
  expect(readSavedEntry('b1')).toBeNull()
})
