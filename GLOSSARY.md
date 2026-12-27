# Virtual Queue

Businesses run waiting lines that people join from their phone. This file fixes the words we use for that.

## Language

### Business side

**Business**:
An organization that uses the app to manage its waiting clients. Its data is separate from every other business.
_Avoid_: Tenant, company, shop

**Service**:
One kind of thing a business offers that people wait for, like "Consultation". Each service has its own queues.
_Avoid_: Department, category

**Counter**:
A place where one client at a time is served. It belongs to one service.
_Avoid_: Desk, window, station

**Owner**:
A person with an account who sets up the business: its services, counters and staff.
_Avoid_: Admin, manager

**Staff**:
A person with an account who runs the queues of one business but does not set it up.
_Avoid_: Agent, employee, operator

**Invite link**:
A one-time link from the owner that lets a new person create a staff account for that business.

### The queue

**Queue**:
One session of waiting for one service, from the moment staff open it until it ends. It is not tied to a calendar day. It is **open** (clients can join), **stopped** (no new clients, but staff still call those waiting) or **ended**.
_Avoid_: Line (fine in screen text, not in code or docs), waitlist

**Client**:
A walk-in person who waits in a queue. A client gives a name and has no account.
_Avoid_: Customer, user, patient, visitor

**Entry**:
One client's participation in one queue.
_Avoid_: Booking, appointment, reservation

**Ticket number**:
The number an entry gets on joining. It never changes, even when the client's place does.
_Avoid_: Position

**Place**:
Where an entry stands in the calling order right now. Clients see it as "people ahead".
_Avoid_: Position, rank

**Out-of-order call**:
Staff calling a chosen client instead of the next one, because the people in the room agree or someone comes back.
_Avoid_: Priority, VIP, skip

**Put back**:
Undoing a call made by mistake. The client returns to their old place, and it does not count as a no-show.
_Avoid_: Undo, requeue

**No-show**:
A called client who did not come to the counter. Staff decide this, never a timer. The first one sends the client to the last place; the second one takes them out of the queue.
_Avoid_: Absent, missed, skipped
