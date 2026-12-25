# Virtual Queue

A virtual queue app — join a line from your phone, see your spot, get notified when it's your turn. No more standing in a room for hours.

Work in progress.

## Stack

FastAPI · async SQLAlchemy · PostgreSQL · Alembic

## Run

```bash
docker compose up -d db
cd backend
pip install -r requirements.txt
alembic upgrade head
psql postgresql://user:password@localhost:5434/virtualqueue -f seeds/dev_seed.sql  # optional dev data
uvicorn app.main:app --reload
```

Docs at `http://localhost:8000/docs`.

Login, sign-up and invite accept are limited per network address (429). Behind a proxy, set uvicorn's `--forwarded-allow-ips` to the proxy's address, or all clients share one limit.

The login cookie is `Secure` by default. For local http, set `COOKIE_SECURE=false`.

## Endpoints

| Method | Path | What |
|---|---|---|
| POST | `/auth/signup` | owner creates a business and is logged in |
| POST | `/auth/login` | log in |
| POST | `/auth/logout` | log out |
| GET | `/auth/me` | who is logged in |
| GET, POST | `/services` | list services, owner creates one |
| PATCH | `/services/{service_id}` | owner renames a service |
| GET, POST | `/services/{service_id}/counters` | list counters, owner creates one |
| PATCH | `/counters/{counter_id}` | owner renames a counter, turns it off (which frees it) or on |
| POST | `/counters/{counter_id}/hold` | hold a counter and free your old one, `take_over` takes it from a colleague |
| POST | `/counters/{counter_id}/leave` | free the counter you hold |
| POST | `/counters/{counter_id}/next` | finish the client at your counter (`finishes`: their entry id, or null) and call the next one |
| POST | `/counters/{counter_id}/call` | call a chosen client (`entry_id`), waiting or taken out for no-shows, and finish yours (`finishes`) |
| POST | `/counters/{counter_id}/no-show` | your client (`entry_id`) did not come: last place the first time, out the second time |
| POST | `/counters/{counter_id}/put-back` | undo a wrong call: your client (`entry_id`) waits again in their old place |
| POST | `/staff/invites` | owner gets a one-time invite token, valid 7 days |
| POST | `/staff/invites/accept` | new staff creates an account with the token and is logged in |
| GET | `/staff` | owner lists staff |
| DELETE | `/staff/{account_id}` | owner removes a staff member |
| POST | `/services/{service_id}/queue` | staff opens a queue, it ends by itself after 24 hours |
| GET | `/services/{service_id}/queue` | the open or stopped queue of a service |
| POST | `/queues/{queue_id}/stop` | no new clients, staff still call those waiting |
| POST | `/queues/{queue_id}/reopen` | a stopped queue takes clients again |
| POST | `/queues/{queue_id}/end` | the queue is over for good |
| POST | `/queues/{queue_id}/join` | client joins, gets a ticket number |
| GET | `/entries/{entry_id}/position` | client polls their ticket number, status, the queue state and how many people are ahead |
| GET | `/health` | liveness check |
