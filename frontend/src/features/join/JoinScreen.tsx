import { useState } from 'react'
import { Navigate, useParams } from 'react-router'
import { getBusinessPage } from '../../api/business'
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
  const { service, isOpen } = useChosenService(data?.services)
  // Kept here, so it is still there after a change of line.
  const [name, setName] = useState('')

  if (saved.checking) return <LoadingPage />
  if (saved.ticket && !joinsAnother) {
    return <SavedTicket ticket={saved.ticket} onJoinAnother={() => setJoinsAnother(true)} />
  }
  if (isUnknown(error)) {
    return (
      <MessagePage title="We cannot find this business">
        <p>The address may be wrong. Scan the QR code again, or ask the staff.</p>
      </MessagePage>
    )
  }
  if (!data) return error ? <LoadProblemPage onRetry={refresh} /> : <LoadingPage />

  const [first, ...others] = data.services
  if (service) {
    return (
      <JoinForm
        key={service.id}
        businessId={businessId}
        businessName={data.name}
        service={service}
        isOpen={isOpen}
        hasOtherLines={data.services.some(({ id }) => id !== service.id)}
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
  return <ServiceList page={data} staleSince={error ? updatedAt : null} />
}
