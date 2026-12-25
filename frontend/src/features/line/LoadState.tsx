import { Button } from '../../ui/Button'

export function Loading() {
  return <p className="late text-lead text-quiet">Loading</p>
}

export function LoadProblem({ onRetry }: { onRetry: () => void }) {
  return (
    <div className="max-w-107">
      <h1 className="text-headline font-strong">The line did not load</h1>
      <p className="mt-4 mb-8 text-lead">Check your internet connection, then try again.</p>
      <Button onClick={onRetry}>Try again</Button>
    </div>
  )
}
