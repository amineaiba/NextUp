import type { ReactNode } from 'react'
import { Button } from './Button'
import { Page } from './Page'

interface MessagePageProps {
  title: string
  children: ReactNode
  action?: ReactNode
}

/** A whole screen that says one thing, and what to do next. */
export function MessagePage({ title, children, action }: MessagePageProps) {
  return (
    <Page action={action}>
      <h1 className="text-headline font-strong">{title}</h1>
      <div className="mt-4 text-lead">{children}</div>
    </Page>
  )
}

export function LoadingPage() {
  return (
    <Page>
      <p className="late text-lead text-quiet">Loading</p>
    </Page>
  )
}

export function LoadProblemPage({ onRetry }: { onRetry: () => void }) {
  return (
    <MessagePage
      title="This page did not load"
      action={<Button onClick={onRetry}>Try again</Button>}
    >
      <p>Check your internet connection, then try again.</p>
    </MessagePage>
  )
}
