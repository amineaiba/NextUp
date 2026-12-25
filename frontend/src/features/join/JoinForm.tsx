import { type FormEvent, useId, useRef, useState } from 'react'
import { Link } from 'react-router'
import type { OpenService } from '../../api/business'
import { Button } from '../../ui/Button'
import { Notice } from '../../ui/Notice'
import { Page } from '../../ui/Page'
import { TextField } from '../../ui/TextField'
import { useJoin } from './useJoin'
import { describeJoinError, describeWaiting, LINE_CLOSED } from './words'

interface JoinFormProps {
  businessId: string
  businessName: string
  service: OpenService
  isOpen: boolean
  hasOtherLines: boolean
  name: string
  onNameChange: (name: string) => void
}

export function JoinForm(props: JoinFormProps) {
  const { businessId, businessName, service, isOpen, hasOtherLines, name, onNameChange } = props
  const formId = useId()
  const form = useRef<HTMLFormElement>(null)
  const [nameMissing, setNameMissing] = useState(false)
  const { busy, error, join } = useJoin(businessId)
  const problem = error ? describeJoinError(error) : isOpen ? null : LINE_CLOSED

  function submit(event: FormEvent) {
    event.preventDefault()
    const typed = name.trim()
    setNameMissing(!typed)
    if (typed) void join(service.queue_id, typed)
    else form.current?.querySelector('input')?.focus()
  }

  return (
    <Page
      action={
        <Button type="submit" form={formId} busy={busy}>
          Join the line
        </Button>
      }
    >
      <h1 className="text-headline font-strong">{service.name}</h1>
      <p className="mt-4 text-lead">
        {isOpen && `${describeWaiting(service.waiting)} at `}
        <bdi>{businessName}</bdi>
        {isOpen && '.'}
      </p>
      {hasOtherLines && (
        <Link
          to={`/b/${businessId}`}
          className="-ms-2 inline-flex min-h-11 items-center px-2 underline underline-offset-4"
        >
          Choose another line
        </Link>
      )}
      <form id={formId} ref={form} onSubmit={submit} noValidate className="mt-8 space-y-4">
        <TextField
          label="Your name"
          hint="The staff use it to call you."
          name="name"
          autoComplete="name"
          autoCapitalize="words"
          enterKeyHint="go"
          maxLength={80}
          value={name}
          onChange={(event) => onNameChange(event.target.value)}
          error={nameMissing && !name.trim() ? 'Write your name to join the line.' : null}
        />
        {problem && <Notice error>{problem}</Notice>}
      </form>
    </Page>
  )
}
