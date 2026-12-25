import { getBusinessPage } from '../../api/business'
import { useAccount } from '../../api/session'
import { usePolling } from '../../api/usePolling'
import { Button } from '../../ui/Button'
import { LoadState } from '../../ui/LoadState'
import { Notice } from '../../ui/Notice'
import { Poster } from './Poster'
import { getClientAddress, isPrivateHost } from './posterAddress'

export function PosterScreen() {
  const { business_id } = useAccount()
  const { data, error, refresh } = usePolling(business_id, () => getBusinessPage(business_id), {
    isFinal: (answer) => answer.data !== null,
  })
  const address = getClientAddress(business_id)

  return (
    <div className="flex grow flex-col gap-8 lg:grid lg:grid-cols-[minmax(0,24rem)_minmax(0,34rem)] lg:grid-rows-[auto_1fr] lg:gap-x-16">
      {/* Without a margin the browser has no room for its own header and footer. */}
      <style>{'@page { size: A4 portrait; margin: 0 }'}</style>
      <div className="print:hidden">
        <h1 className="text-headline font-strong">Poster</h1>
        <p className="mt-4 text-lead">Print it on A4 paper. Put it where people come in.</p>
        {isPrivateHost(location.hostname) && (
          <div className="mt-4">
            <Notice>
              Phones of clients cannot open this code. Its address, {location.host}, works only on
              this computer or this network. Open NextUp at its public address, then print.
            </Notice>
          </div>
        )}
      </div>
      {data ? (
        <>
          <div className="-mx-5 bg-floor p-5 md:mx-0 lg:row-span-2 print:m-0 print:bg-paper print:p-0">
            <Poster businessName={data.name} address={address} />
          </div>
          <div className="sticky bottom-0 mt-auto bg-paper pt-2 pb-[max(1.25rem,env(safe-area-inset-bottom))] lg:static lg:mt-0 print:hidden">
            <Button onClick={() => print()}>Print the poster</Button>
          </div>
        </>
      ) : (
        <LoadState error={error} onRetry={refresh} />
      )}
    </div>
  )
}
