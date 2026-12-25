const HOME = '/work'

/** Where to go after log in. Anything that could leave the app becomes the line screen. */
export function safeReturnPath(next: string | null): string {
  if (!next?.startsWith('/') || !URL.canParse(next, location.origin)) return HOME
  const { origin, pathname, search } = new URL(next, location.origin)
  // The browser cleans the path first: `/.//evil.com` becomes `//evil.com`.
  if (origin !== location.origin || pathname.startsWith('//')) return HOME
  return pathname + search
}
