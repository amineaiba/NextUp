import { Button } from './Button'
import { Notice } from './Notice'

/** The first load of a part of a screen, or why it did not work. */
export function LoadState({ error, onRetry }: { error: unknown; onRetry: () => void }) {
  if (!error) return <p className="late text-lead text-quiet">Loading</p>
  return (
    <div className="max-w-107 space-y-4">
      <Notice error>This did not load. Check your internet connection, then try again.</Notice>
      <Button onClick={onRetry}>Try again</Button>
    </div>
  )
}
