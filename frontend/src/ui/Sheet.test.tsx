import { act, fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { Sheet } from './Sheet'

test('asks to close for the person, never for the parent', async () => {
  const onClose = vi.fn()
  const sheet = (open: boolean) => (
    <Sheet open={open} onClose={onClose} title="Add a client">
      <input aria-label="Name" />
    </Sheet>
  )
  const { rerender } = render(sheet(true))
  const dialog = screen.getByRole('dialog', { name: 'Add a client' })

  fireEvent(dialog, new Event('cancel', { cancelable: true }))
  await userEvent.click(dialog)
  expect(onClose).toHaveBeenCalledTimes(2)
  expect(dialog).toBeVisible()

  // A press from the field to the backdrop: the browser gives the click to the dialog.
  fireEvent.pointerDown(screen.getByLabelText('Name'))
  fireEvent.click(dialog)
  expect(onClose).toHaveBeenCalledTimes(2)

  rerender(sheet(false))
  await act(() => new Promise((resolve) => setTimeout(resolve, 5)))
  expect(dialog).not.toBeVisible()
  expect(onClose).toHaveBeenCalledTimes(2)
})
