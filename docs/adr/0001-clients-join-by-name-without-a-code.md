# Clients join by name, without a code

Clients scan a QR code, type a name, and get a secret link to their entry. The first design asked for an email and a one-time code. We dropped it because it is slow for a person standing at the door, and the app could not work at all without sending emails.

## Considered Options

- **Email + one-time code**: stops fake joins and gives one entry per email, but adds a slow step for everyone.
- **Name only** (chosen): fast, and it works before the app can send emails.

## Consequences

- Fake joins are possible. We allow at most 20 joins a minute from one network, and staff can remove an entry.
- "One active entry per queue" is checked per phone, not per email. Someone who clears their browser can join twice.
- The secret link is the only proof that an entry belongs to a client, so it must be impossible to guess.
