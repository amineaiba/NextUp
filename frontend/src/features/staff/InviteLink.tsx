import { useEffect, useRef, useState } from 'react'
import { Button } from '../../ui/Button'

/** Remount it for each link. */
export function InviteLink({ link }: { link: string }) {
  const text = useRef<HTMLParagraphElement>(null)
  const [said, setSaid] = useState('')
  const canShare = typeof navigator.share === 'function'

  // The new link shows above the button that made it.
  useEffect(() => text.current?.focus(), [])

  async function share() {
    try {
      await navigator.share({ title: 'Your invite to NextUp', url: link })
    } catch (error) {
      const closed = error instanceof DOMException && error.name === 'AbortError'
      if (!closed) setSaid('Sharing did not work. Copy the link instead.')
    }
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(link)
      setSaid('The link is copied.')
    } catch {
      setSaid('Copying did not work. Select the link and copy it yourself.')
    }
  }

  return (
    <div className="mb-2 space-y-2">
      <p
        ref={text}
        tabIndex={-1}
        aria-label={`Invite link: ${link}`}
        className="rounded-control bg-floor px-4 py-3 break-all select-all"
      >
        {link}
      </p>
      <p className="font-control">You see this link only now. Send it before you leave this page.</p>
      <p role="status">{said}</p>
      {canShare && <Button onClick={share}>Share the link</Button>}
      <Button look={canShare ? 'secondary' : 'primary'} onClick={copy}>
        Copy the link
      </Button>
    </div>
  )
}
