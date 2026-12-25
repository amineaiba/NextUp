import { MessagePage } from '../ui/MessagePage'

export function NotFound() {
  return (
    <MessagePage title="There is no page here">
      <p>The address may be wrong. To join a line, scan the QR code of the business again.</p>
    </MessagePage>
  )
}
