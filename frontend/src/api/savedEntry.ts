// The last entry this phone made at each business, so a second scan finds it.
// Storage can be blocked by the browser. The app then works without this memory.

function keyOf(businessId: string): string {
  return `nextup.entry.${businessId}`
}

export function saveEntry(businessId: string, entryId: string): void {
  try {
    localStorage.setItem(keyOf(businessId), entryId)
  } catch {
    // Nothing to do: see above.
  }
}

export function readSavedEntry(businessId: string): string | null {
  try {
    return localStorage.getItem(keyOf(businessId))
  } catch {
    return null
  }
}

export function forgetEntry(businessId: string, entryId: string): void {
  // The client may have joined another line since: that newer entry stays.
  if (readSavedEntry(businessId) !== entryId) return
  try {
    localStorage.removeItem(keyOf(businessId))
  } catch {
    // Nothing to do: see above.
  }
}
