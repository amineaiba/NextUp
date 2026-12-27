import { useState } from 'react'
import type { Account } from '../../api/auth'
import { Button } from '../../ui/Button'
import { Notice } from '../../ui/Notice'
import { Sheet } from '../../ui/Sheet'
import { TextButton } from '../../ui/TextButton'
import { useRemove } from './useRemove'

interface PersonRowProps {
  person: Account
  /** Missing for the owner, who stays. */
  onRemoved?: () => void
}

export function PersonRow({ person, onRemoved }: PersonRowProps) {
  return (
    <li className="flex flex-wrap items-center justify-between gap-x-4 bg-floor px-5 py-3">
      <div className="grow basis-48">
        <p className="text-lead font-control">{person.name}</p>
        <p className="text-quiet">{person.email}</p>
        {!onRemoved && <p className="text-quiet">You, the owner</p>}
      </div>
      {onRemoved && <RemovePerson person={person} onRemoved={onRemoved} />}
    </li>
  )
}

function RemovePerson({ person, onRemoved }: Required<PersonRowProps>) {
  const [asking, setAsking] = useState(false)
  const { busy, problem, remove, clearProblem } = useRemove(person.id, onRemoved)

  function ask() {
    clearProblem()
    setAsking(true)
  }

  function keep() {
    if (!busy) setAsking(false)
  }

  return (
    <div className="-mx-2 shrink-0">
      <TextButton aria-label={`Remove ${person.name}`} onClick={ask}>
        Remove
      </TextButton>
      <Sheet open={asking} onClose={keep} title={`Remove ${person.name}?`}>
        <p className="mt-2 text-lead">
          They are logged out at once and leave their counter. To come back, they need a new invite
          link and another email.
        </p>
        <div className="mt-8 space-y-2">
          {problem && <Notice error>{problem}</Notice>}
          <Button look="danger" busy={busy} onClick={remove}>
            Remove from staff
          </Button>
          <Button busy={busy} onClick={keep}>
            Keep
          </Button>
        </div>
      </Sheet>
    </div>
  )
}
