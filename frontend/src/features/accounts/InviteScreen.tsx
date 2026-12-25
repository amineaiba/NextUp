import { useLocation } from 'react-router'
import { acceptInvite } from '../../api/auth'
import { ApiError } from '../../api/client'
import { ButtonLink } from '../../ui/Button'
import { GoTo } from '../../ui/GoTo'
import { MessagePage } from '../../ui/MessagePage'
import { AccountPage } from './AccountPage'
import { EmailField, NameField, PasswordField } from './fields'
import { useAccountForm } from './useAccountForm'

export function InviteScreen() {
  const token = useLocation().hash.slice(1)
  return token ? <InviteForm key={token} token={token} /> : <DeadInvite />
}

function InviteForm({ token }: { token: string }) {
  const form = useAccountForm({
    fields: ['name', 'email', 'password'],
    isNewAccount: true,
    send: (values) => acceptInvite({ token, ...values }),
  })
  const { fields } = form.problem

  // This replaces the address, so the token does not stay in the history.
  if (form.done) return <GoTo to="/work" />
  if (isDeadInvite(form.error)) return <DeadInvite />
  return (
    <AccountPage
      title="Create your staff account"
      intro="You were invited to work with the line of a business."
      form={form}
      button="Create the account"
      other={{ question: 'Already have an account?', to: '/login', label: 'Log in' }}
    >
      <NameField error={fields.name} />
      <EmailField error={fields.email} />
      <PasswordField isNew error={fields.password} />
    </AccountPage>
  )
}

function DeadInvite() {
  return (
    <MessagePage
      title="This invite link does not work"
      action={<ButtonLink to="/login">Log in</ButtonLink>}
    >
      <p>It was already used, or it is too old. Ask the owner for a new one.</p>
      <p className="mt-4">If you already made your account with it, log in.</p>
    </MessagePage>
  )
}

function isDeadInvite(error: unknown): boolean {
  return (
    error instanceof ApiError && (error.status === 404 || error.invalidFields.includes('token'))
  )
}
