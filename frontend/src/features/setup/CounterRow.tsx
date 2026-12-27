import { useState } from 'react'
import { useAccount } from '../../api/session'
import type { Counter } from '../../api/setup'
import { Notice } from '../../ui/Notice'
import { TextButton } from '../../ui/TextButton'
import { NameForm } from './NameForm'
import { TurnOffSheet } from './TurnOffSheet'
import { useInPlace } from './useInPlace'
import { useTurn } from './useTurn'

interface CounterRowProps {
  counter: Counter
  otherLabels: string[]
  onRename: (label: string) => Promise<void>
  onTurn: (on: boolean) => Promise<void>
}

export function CounterRow({ counter, otherLabels, onRename, onTurn }: CounterRowProps) {
  const { label, is_active, held_by } = counter
  const { id } = useAccount()
  const rename = useInPlace()
  const [asking, setAsking] = useState(false)
  const { busy, problem, turn } = useTurn(onTurn)
  const isMine = held_by?.id === id

  if (rename.open) {
    return (
      <li className="bg-floor px-5 py-3">
        <NameForm
          thing="counter"
          label="Name of the counter"
          button="Save"
          current={label}
          taken={otherLabels}
          save={onRename}
          onSaved={rename.hide}
          onCancel={rename.hide}
        />
      </li>
    )
  }

  return (
    <li className="bg-floor px-5 py-3">
      <div className="flex flex-wrap items-center justify-between gap-x-4">
        <div className="grow basis-36">
          <h3 className={`text-lead font-control ${is_active ? '' : 'text-quiet'}`}>{label}</h3>
          {!is_active && <p className="text-quiet">Turned off</p>}
          {held_by && <p className="text-quiet">Used by {isMine ? 'you' : held_by.name}</p>}
        </div>
        <div className="-mx-2 flex gap-2">
          <TextButton ref={rename.opener} aria-label={`Rename ${label}`} onClick={rename.show}>
            Rename
          </TextButton>
          <TextButton
            busy={busy}
            aria-label={`Turn ${is_active ? 'off' : 'on'} ${label}`}
            onClick={() => (held_by ? setAsking(true) : void turn(!is_active))}
          >
            {is_active ? 'Turn off' : 'Turn on'}
          </TextButton>
        </div>
      </div>
      {problem && !asking && (
        <div className="mt-2">
          <Notice error>{problem}</Notice>
        </div>
      )}
      <TurnOffSheet
        open={asking}
        label={label}
        holder={held_by && (isMine ? 'You are' : `${held_by.name} is`)}
        busy={busy}
        problem={problem}
        onTurnOff={async () => {
          if (await turn(false)) setAsking(false)
        }}
        onClose={() => !busy && setAsking(false)}
      />
    </li>
  )
}
