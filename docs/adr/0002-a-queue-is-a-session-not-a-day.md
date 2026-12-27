# A queue is a session, not a day

A queue starts when staff open it and lasts until they end it, or until 24 hours after opening. The first design had one queue per service per calendar day. That breaks for a business open past midnight, and "today" would need a timezone for every business.

## Consequences

- No timezone is needed to run a queue.
- A service has at most one live queue (open or stopped) at a time, instead of one per date.
- A stopped queue can be opened again. An ended one cannot: opening again starts a new queue, with numbers from 1.
