import { Button } from '../../ui/Button'
import { Notice } from '../../ui/Notice'
import { InviteLink } from './InviteLink'
import { useInvite } from './useInvite'

export function InviteSection() {
  const { link, busy, problem, create } = useInvite()
  return (
    <section className="mt-auto max-w-107 pt-10 lg:mt-0 lg:pt-0">
      <h2 className="text-title font-strong">Invite someone</h2>
      <p className="mt-2 mb-5">
        Send a link to one person. They use it to make their own account. It works once and for
        7&nbsp;days.
      </p>
      {link && <InviteLink key={link} link={link} />}
      <div className="space-y-2">
        {problem && <Notice error>{problem}</Notice>}
        <Button look={link ? 'secondary' : 'primary'} busy={busy} onClick={create}>
          {link ? 'Create another link' : 'Create an invite link'}
        </Button>
      </div>
    </section>
  )
}
