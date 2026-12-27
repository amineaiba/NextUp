import { signUp } from '../../api/auth'
import { useSession } from '../../api/session'
import { GoTo } from '../../ui/GoTo'
import { TextField } from '../../ui/TextField'
import { AccountPage } from './AccountPage'
import { EmailField, NameField, PasswordField } from './fields'
import { useAccountForm } from './useAccountForm'

export function SignupScreen() {
  const { account } = useSession()
  const form = useAccountForm({
    fields: ['business_name', 'name', 'email', 'password'],
    isNewAccount: true,
    send: signUp,
  })
  const { fields } = form.problem

  if (account) return <GoTo to="/setup" />
  return (
    <AccountPage
      title="Create a business"
      form={form}
      button="Create the business"
      other={{ question: 'Already have an account?', to: '/login', label: 'Log in' }}
    >
      <TextField
        label="Business name"
        hint="Your clients see it when they join a line."
        name="business_name"
        autoComplete="organization"
        autoCapitalize="words"
        enterKeyHint="next"
        maxLength={80}
        error={fields.business_name}
      />
      <NameField error={fields.name} />
      <EmailField error={fields.email} />
      <PasswordField isNew error={fields.password} />
    </AccountPage>
  )
}
