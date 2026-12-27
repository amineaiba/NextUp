import type { CSSProperties } from 'react'

/** As big as fits: a short label stays on one line, a long one wraps between words. */
export function CallToCounter({ counter }: { counter: string }) {
  const longestWord = Math.max(...counter.split(/\s+/).map((word) => word.length))
  const letters = counter.length <= 12 ? counter.length : longestWord
  return (
    <p className="@container">
      <span
        style={{ '--letters': letters } as CSSProperties}
        className="block text-[length:clamp(2.5rem,calc(100cqi/(var(--letters)*0.6)),4.5rem)] leading-none font-strong tracking-[-0.02em]"
      >
        Go to <bdi className="block">{counter}</bdi>
      </span>
    </p>
  )
}
