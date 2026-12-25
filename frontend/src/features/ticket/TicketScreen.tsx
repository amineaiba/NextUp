import { useParams } from 'react-router'
import { isUnknown } from '../../api/client'
import { getPlace, isActive } from '../../api/entries'
import { usePolling } from '../../api/usePolling'
import { LoadingPage, LoadProblemPage, MessagePage } from '../../ui/MessagePage'
import { StaleNotice } from '../../ui/Notice'
import { Page } from '../../ui/Page'
import { TicketNumber } from '../../ui/TicketNumber'
import { describePlace } from './words'

export function TicketScreen() {
  const { entryId = '' } = useParams()
  const { data, error, updatedAt, refresh } = usePolling(entryId, () => getPlace(entryId), {
    isFinal: (answer) =>
      isUnknown(answer.error) || (answer.data !== null && !isActive(answer.data)),
  })

  if (isUnknown(error)) {
    return (
      <MessagePage title="We cannot find this ticket">
        <p>The address may be wrong. Scan the QR code of the business to join its line.</p>
      </MessagePage>
    )
  }
  if (!data) return error ? <LoadProblemPage onRetry={refresh} /> : <LoadingPage />

  return (
    <Page tone={isActive(data) && data.status === 'called' ? 'signal' : 'paper'}>
      <h1>
        <span className="sr-only">Your ticket number is</span>{' '}
        <TicketNumber value={data.ticket_number} />
      </h1>
      <p role="status" className="mt-8 text-headline font-strong text-balance">
        {describePlace(data)}
      </p>
      <p className="mt-4 text-lead">{data.service_name}</p>
      <div className="mt-6">{error ? <StaleNotice updatedAt={updatedAt} /> : null}</div>
    </Page>
  )
}
