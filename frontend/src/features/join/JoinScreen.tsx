import { useState } from 'react'
import { Navigate, useParams } from 'react-router'
import { getBusinessPage, type OpenService } from '../../api/business'
import { isUnknown } from '../../api/client'
import { usePolling } from '../../api/usePolling'
import { LoadingPage, LoadProblemPage, MessagePage } from '../../ui/MessagePage'
import { JoinForm } from './JoinForm'
import { SavedTicket } from './SavedTicket'
import { ServiceList } from './ServiceList'
import { useChosenService } from './useChosenService'
import { useSavedTicket } from './useSavedTicket'

export function JoinScreen() {
  const { businessId = '' } = useParams()
  return <JoinFlow key={businessId} businessId={businessId} />
}

function JoinFlow({ businessId }: { businessId: string }) {
  const { data, error, updatedAt, refresh } = usePolling(
    businessId,
    () => getBusinessPage(businessId),
    { isFinal: (answer) => isUnknown(answer.error) },
  )
  const saved = useSavedTicket(businessId)
  const [joinsAnother, setJoinsAnother] = useState(false)
  const chosen = useChosenService(data?.services)
  // shortcut: names are not unique, so a second service with this name is hidden too.
  // Compare IDs when the place answer has the service ID.
  const isTicketLine = ({ name }: OpenService) => name === saved.ticket?.service_name
  const lines = data?.services.filter((line) => !isTicketLine(line)) ?? []
  const service = chosen.service && !isTicketLine(chosen.service) ? chosen.service : null
  // Kept here, so it is still there after a change of line.
  const [name, setName] = useState('')

  if (saved.checking) return <LoadingPage />
  if (saved.ticket && (!joinsAnother || (lines.length === 0 && !service))) {
    return (
      <SavedTicket
        ticket={saved.ticket}
        onJoinAnother={lines.length > 0 ? () => setJoinsAnother(true) : undefined}
      />
    )
  }
  if (isUnknown(error)) {
    return (
      <MessagePage title="We cannot find this business">
        <p>The address may be wrong. Scan the QR code again, or ask the staff.</p>
      </MessagePage>
    )
  }
  if (!data) return error ? <LoadProblemPage onRetry={refresh} /> : <LoadingPage />

  const [first, ...others] = lines
  if (service) {
    return (
      <JoinForm
        key={service.id}
        businessId={businessId}
        businessName={data.name}
        service={service}
        isOpen={chosen.isOpen}
        hasOtherLines={lines.some(({ id }) => id !== service.id)}
        name={name}
        onNameChange={setName}
      />
    )
  }
  if (!first) {
    return (
      <MessagePage title="The line is closed now">
        <p>
          <bdi>{data.name}</bdi> takes no new people right now. Ask the staff when it opens. You can
          keep this page open, it updates by itself.
        </p>
      </MessagePage>
    )
  }
  if (others.length === 0) return <Navigate replace to={`?service=${first.id}`} />
  return (
    <ServiceList
      businessName={data.name}
      services={lines}
      staleSince={error ? updatedAt : null}
    />
  )
}
