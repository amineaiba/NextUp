import type { ReactNode } from 'react'
import { Button } from '../../ui/Button'
import { TextField } from '../../ui/TextField'
import { type NameFormOptions, useNameForm } from './useNameForm'

interface FirstStepProps extends NameFormOptions {
  title: string
  intro: ReactNode
  label: string
  hint: string
  button: string
}

/** The only thing on the screen of a new owner. */
export function FirstStep({ title, intro, label, hint, button, ...options }: FirstStepProps) {
  const { busy, formProps, fieldProps } = useNameForm(options)
  return (
    <section className="flex max-w-107 grow flex-col md:grow-0">
      <h2 className="text-title font-strong">{title}</h2>
      <p className="mt-2 text-lead">{intro}</p>
      <form {...formProps} className="mt-8 [&_input]:scroll-mb-40">
        <TextField {...fieldProps} label={label} hint={hint} />
      </form>
      <div className="sticky bottom-0 mt-auto bg-paper pt-8 pb-[max(1.25rem,env(safe-area-inset-bottom))]">
        <Button type="submit" form={formProps.id} busy={busy}>
          {button}
        </Button>
      </div>
    </section>
  )
}
