import { type EntryPlace, isActive } from '../../api/entries'

export function describePlace(place: EntryPlace): string {
  if (!isActive(place)) return 'This ticket is finished'
  if (place.status === 'called') return `Your turn, go to ${place.counter_label ?? 'the counter'}`
  if (place.people_ahead === 0) return 'You are next'
  return place.people_ahead === 1
    ? '1 person ahead of you'
    : `${place.people_ahead} people ahead of you`
}
