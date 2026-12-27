import { useSearchParams } from 'react-router'
import { logIn } from '../../api/auth'
import { useSession } from '../../api/session'
import { GoTo } from '../../ui/GoTo'
import { AccountPage } from './AccountPage'
import { EmailField, PasswordField } from './fields'
import { safeReturnPath } from './returnPath'
import { useAccountForm } from './useAccountForm'

export function LoginScreen() {
  const [params] = useSearchParams()
  const { account, ended } = useSession()
  const form = useAccountForm({ fields: ['email', 'password'], isNewAccount: false, send: logIn })
  const { fields } = form.problem

  if (account) return <GoTo to={safeReturnPath(params.get('next'))} />
  return (
    <AccountPage
      title="Log in"
      intro={ended === 'lost' && 'You were logged out. Log in again to continue.'}
      form={form}
      button="Log in"
      other={{ question: 'New to NextUp?', to: '/signup', label: 'Create a business' }}
    >
      <EmailField error={fields.email} />
      <PasswordField error={fields.password} />
    </AccountPage>
  )
}
