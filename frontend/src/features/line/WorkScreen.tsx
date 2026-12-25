import { useState } from 'react'
import type { NamedEntry } from '../../api/counters'
import type { BoardEntry } from '../../api/queues'
import { Button } from '../../ui/Button'
import { LoadState } from '../../ui/LoadState'
import { Notice, StaleNotice } from '../../ui/Notice'
import { TextButton } from '../../ui/TextButton'
import { AddClientSheet } from './AddClientSheet'
import { ClientLists } from './ClientLists'
import { ClientSheet } from './ClientSheet'
import { CurrentClient } from './CurrentClient'
import { mainAction, readLine } from './lineState'
import { OptionsSheets } from './OptionsSheets'
import { useLineActions } from './useLineActions'
import { useLineData } from './useLineData'
import type { Workplace } from './usePlaces'
import { useTapGuard } from './useTapGuard'
import { describeOtherQueue, describeQueue, nameOf } from './words'

type OpenSheet =
  | { kind: 'add' }
  /** `queueId` is the line it was opened for. */
  | { kind: 'options' | 'end'; queueId: string | null }
  | { kind: 'added'; entry: NamedEntry }
  | { kind: 'client'; entry: BoardEntry }

interface WorkScreenProps {
  workplace: Workplace
  onLost: () => void
  onChangeCounter: () => void
}

export function WorkScreen({ workplace, onLost, onChangeCounter }: WorkScreenProps) {
  const { data, error, updatedAt, refresh, change } = useLineData(workplace, onLost)
  const actions = useLineActions(workplace, data, {
    onChange: change,
    onUnsure: refresh,
    onLost,
  })
  const { busy, message } = actions
  const [sheet, setSheet] = useState<OpenSheet | null>(null)

  const line = data && readLine(data)
  const main = line && mainAction(line)
  const shownSheet = sheet && ('entry' in sheet ? `${sheet.kind} ${sheet.entry.id}` : sheet.kind)
  const guarded = useTapGuard(
    [line?.current?.id, main?.label, line?.queue?.id, line?.queue?.status, shownSheet].join(' '),
  )

  if (!line || !main) return <LoadState error={error} onRetry={refresh} />

  const { queue, current } = line
  const queueId = queue?.id ?? null
  const chosen =
    sheet?.kind === 'client'
      ? [...line.waiting, ...line.out].find(({ id }) => id === sheet.entry.id)
      : undefined
  if (sheet?.kind === 'client' && !chosen && !busy) {
    setSheet(null)
    actions.say({ text: `${nameOf(sheet.entry)} was called at another counter or left the line.` })
  }

  // A colleague ended or opened a line: these buttons must never act on another one.
  if (sheet && 'queueId' in sheet && sheet.queueId !== queueId && !busy) {
    setSheet(null)
    actions.say({ text: describeOtherQueue(sheet.queueId) })
  }

  const close = guarded(() => !busy && setSheet(null))
  /** Run it, then close the sheet it came from. The result shows on the page. */
  const run = (action: () => Promise<void>) =>
    guarded(() => void action().then(() => setSheet(null)))()

  return (
    <div className="flex grow flex-col wide:grid wide:max-w-6xl wide:grow-0 wide:grid-cols-2 wide:gap-x-12">
      <p role="status" className="sr-only">
        {current ? `${nameOf(current)} is at your counter.` : 'Nobody is at your counter.'}{' '}
        {!message?.error && message?.text}
      </p>
      {/* On a phone its parts are in the page, so the button can stay at the bottom. */}
      <div className="contents wide:sticky wide:top-8 wide:block wide:self-start">
        <div className="flex flex-wrap items-start gap-x-4">
          <div className="grow basis-40">
            <h1 className="text-title font-strong">{workplace.service.name}</h1>
            <p>
              <bdi>{workplace.counter.label}</bdi>. {describeQueue(queue)}
            </p>
          </div>
          <div className="-mx-2 shrink-0">
            <TextButton onClick={() => setSheet({ kind: 'options', queueId })}>Options</TextButton>
          </div>
        </div>
        {Boolean(error) && (
          <div className="mt-4">
            <StaleNotice updatedAt={updatedAt} />
          </div>
        )}
        {current ? (
          <CurrentClient
            client={current}
            busy={busy}
            onNoShow={() => run(() => actions.noShow(current))}
            onPutBack={() => run(() => actions.putBack(current))}
          />
        ) : (
          <p className="mt-6 text-lead">
            {queue ? 'Nobody is at your counter.' : 'Open the line to let clients join.'}
          </p>
        )}
        <div className="sticky bottom-0 order-2 -mx-5 mt-auto -mb-[max(1.25rem,env(safe-area-inset-bottom))] space-y-2 bg-paper px-5 pt-2 pb-[max(1.25rem,env(safe-area-inset-bottom))] wide:static wide:mx-0 wide:mt-2 wide:mb-0 wide:px-0 wide:pb-0">
          {message && <Notice error={message.error}>{message.text}</Notice>}
          <Button
            busy={busy}
            off={main.does === 'nothing'}
            onClick={() => run(main.does === 'open' ? actions.open : actions.callNext)}
          >
            {main.label}
          </Button>
        </div>
      </div>
      <div className="order-1 mt-8 pb-6 wide:mt-0">
        <ClientLists
          line={line}
          onChoose={(entry) => setSheet({ kind: 'client', entry })}
          onAdd={() => setSheet({ kind: 'add' })}
        />
      </div>

      <ClientSheet
        entry={chosen ?? null}
        current={current}
        busy={busy}
        onCall={(entry) => run(() => actions.callNow(entry))}
        onRemove={(entry) => run(() => actions.remove(entry))}
        onClose={close}
      />
      <OptionsSheets
        open={sheet?.kind === 'options' || sheet?.kind === 'end' ? sheet.kind : null}
        line={line}
        busy={busy}
        onChangeQueue={(from, action) => run(() => actions.changeQueue(from, action))}
        onAskToEnd={guarded(() => setSheet({ kind: 'end', queueId }))}
        onChangeCounter={guarded(onChangeCounter)}
        onClose={close}
      />
      <AddClientSheet
        open={sheet?.kind === 'add' || sheet?.kind === 'added'}
        queueId={queue?.id}
        added={sheet?.kind === 'added' ? sheet.entry : null}
        onAdded={(entry) => {
          setSheet({ kind: 'added', entry })
          refresh()
        }}
        onUnsure={refresh}
        onClose={close}
      />
    </div>
  )
}
