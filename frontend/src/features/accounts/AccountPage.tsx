import type { ComponentProps, ReactNode } from 'react'
import { Link } from 'react-router'
import { Button } from '../../ui/Button'
import { Notice } from '../../ui/Notice'
import { Page } from '../../ui/Page'
import type { useAccountForm } from './useAccountForm'

interface AccountPageProps {
  title: string
  intro?: ReactNode
  form: ReturnType<typeof useAccountForm>
  button: string
  /** The way to the other form. */
  other: { question: string; to: string; label: string }
  children: ComponentProps<'form'>['children']
}

export function AccountPage({ title, intro, form, button, other, children }: AccountPageProps) {
  return (
    <Page
      action={
        <>
          {form.problem.form && <Notice error>{form.problem.form}</Notice>}
          <Button type="submit" form={form.formProps.id} busy={form.busy}>
            {button}
          </Button>
        </>
      }
    >
      <h1 className="text-headline font-strong">{title}</h1>
      {intro && <div className="mt-4 text-lead">{intro}</div>}
      <form {...form.formProps} className="mt-8 space-y-6 [&_input]:scroll-mb-40">
        {children}
      </form>
      <p className="mt-4">
        {other.question}{' '}
        <Link
          to={other.to}
          className="inline-flex min-h-11 items-center font-control underline underline-offset-4"
        >
          {other.label}
        </Link>
      </p>
    </Page>
  )
}
