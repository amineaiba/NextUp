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
| PATCH | `/counters/{counter_id}` | owner renames a counter, turns it off or on |
| POST | `/staff/invites` | owner gets a one-time invite token, valid 7 days |
| POST | `/staff/invites/accept` | new staff creates an account with the token and is logged in |
| GET | `/staff` | owner lists staff |
| DELETE | `/staff/{account_id}` | owner removes a staff member |
| POST | `/queues/{queue_id}/join` | client joins, gets a position |
| POST | `/queues/{queue_id}/call-next` | staff calls next person to a counter |
| POST | `/entries/{entry_id}/done` | staff marks the person served |
| GET | `/entries/{entry_id}/position` | client polls their status and how many people are ahead |
| GET | `/health` | liveness check |
