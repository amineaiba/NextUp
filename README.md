# Virtual Queue

A virtual queue app — join a line from your phone, see your spot, get notified when it's your turn. No more standing in a room for hours.

Work in progress.

## Stack

FastAPI · async SQLAlchemy · PostgreSQL · Alembic

React · Vite · TypeScript · Tailwind

## Run

The API:

```bash
docker compose up -d db
cd backend
pip install -r requirements.txt
alembic upgrade head
psql postgresql://user:password@localhost:5434/virtualqueue -f seeds/dev_seed.sql  # optional dev data
uvicorn app.main:app --reload
```

Docs at `http://localhost:8000/docs`.

The web app, in a second terminal (Node 22):

```bash
cd frontend
npm ci
npm run dev
```

With the dev data, open `http://localhost:5173/b/11111111-1111-1111-1111-111111111111`. The TV display is the same address with `/tv/` instead of `/b/`. The app calls `/api/...` on its own address, and Vite passes it to the API without the `/api`. For an API somewhere else, set `API_URL`. How the code is organized: `frontend/README.md`.

Join, login, sign-up and invite accept are limited per network address (429). Behind a proxy, set uvicorn's `--forwarded-allow-ips` to the proxy's address, or all clients share one limit.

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
| GET | `/counters/{counter_id}/current` | the client now at the counter you hold, or null, also after their queue ended |
| POST | `/counters/{counter_id}/next` | finish the client at your counter (`finishes`: their entry id, or null) and call the next one |
| POST | `/counters/{counter_id}/call` | call a chosen client (`entry_id`), waiting or taken out for no-shows, and finish yours (`finishes`) |
| POST | `/counters/{counter_id}/no-show` | your client (`entry_id`) did not come: last place the first time, out the second time |
| POST | `/counters/{counter_id}/put-back` | undo a wrong call: your client (`entry_id`) waits again in their old place, or is out again |
| POST | `/staff/invites` | owner gets a one-time invite token, valid 7 days |
| POST | `/staff/invites/accept` | new staff creates an account with the token and is logged in |
| GET | `/staff` | owner lists staff |
| DELETE | `/staff/{account_id}` | owner removes a staff member |
| POST | `/services/{service_id}/queue` | staff opens a queue, it ends by itself after 24 hours |
| GET | `/services/{service_id}/queue` | the open or stopped queue of a service |
| POST | `/queues/{queue_id}/stop` | no new clients, staff still call those waiting |
| POST | `/queues/{queue_id}/reopen` | a stopped queue takes clients again |
| POST | `/queues/{queue_id}/end` | the queue is over for good |
| GET | `/queues/{queue_id}/entries` | staff see called, waiting and out clients |
| POST | `/queues/{queue_id}/entries` | staff add a client without a phone by `name`, open queue only |
| POST | `/entries/{entry_id}/remove` | staff remove a waiting, called or out client |
| GET | `/public/businesses/{business_id}` | no login: business name and its services with an open queue |
| GET | `/public/businesses/{business_id}/display` | no login: the TV display, called ticket numbers and counters of each live queue, no names |
| POST | `/public/queues/{queue_id}/join` | client joins with a `name`, gets a ticket number, the same phone gets its entry back |
| GET | `/public/entries/{entry_id}` | client polls their ticket number, state, people ahead, no-shows, queue state, business, service and counter |
| POST | `/public/entries/{entry_id}/leave` | client leaves the queue |
| GET | `/health` | liveness check |
