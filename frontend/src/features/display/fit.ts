import type { CSSProperties } from 'react'

const ONE_LINE = 12

/** About how wide a text is, in em. Capitals, m and w are the wide ones. */
function widthOf(text: string): number {
  return [...text].reduce((sum, letter) => sum + (/[\p{Lu}mw]/u.test(letter) ? 0.78 : 0.56), 0)
}

/** For the CSS: how much width a counter label needs, and how tall it may be. */
export function fitLabel(label: string): CSSProperties {
  if (label.length <= ONE_LINE) {
    return { '--ems': widthOf(label), '--tallest': '58cqb' } as CSSProperties
  }
  const longestWord = Math.max(...label.split(/\s+/).map(widthOf))
  // Two lines are never equally full, so count a bit more than half.
  const ems = Math.max(longestWord, widthOf(label) * 0.6)
  return { '--ems': ems, '--tallest': '42cqb' } as CSSProperties
}

export function isLongName(name: string): boolean {
  return name.length > 26
}
