# NextUp

**Wait in line from your phone.** Scan a QR code, type your name, and follow your place. No app, no account.

![A client joins the line on a phone, staff call the next number, and the phone and the TV turn yellow](.github/demo.gif)

[![CI](https://github.com/amineaiba/NextUp/actions/workflows/ci.yml/badge.svg?branch=dev)](https://github.com/amineaiba/NextUp/actions/workflows/ci.yml)

## What it does

- **Clients** join from a QR code and see how many people are ahead. The page turns yellow when it is their turn.
- **Staff** call the next client, call someone out of order, or mark a no-show.
- **Owners** set up services and counters, invite staff, and print the QR poster.
- **The TV** in the waiting room shows which number goes to which counter.

The app works today on your computer. Putting it online is the next step.

## Run it

You need Docker, [uv](https://docs.astral.sh/uv/) and Node 22.

```bash
# 1. The API
docker compose up -d db
cd backend
uv venv --python 3.12 && source .venv/bin/activate
uv pip install -r requirements.txt
export DATABASE_URL=postgresql+asyncpg://user:password@localhost:5434/virtualqueue
alembic upgrade head
COOKIE_SECURE=false uvicorn app.main:app --reload
```

```bash
# 2. The web app, in a second terminal
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173/signup` and create your business.

## How it is built

```mermaid
flowchart LR
    C[Client phone] --> W[Web app<br/>React, TypeScript]
    S[Staff and owner] --> W
    T[TV display] --> W
    W -->|asks again every few seconds| A[API<br/>FastAPI]
    A --> D[(PostgreSQL)]
```

- **No duplicate numbers.** One atomic SQL update gives each ticket, even when two people join in the same second.
- **Ready for more servers.** The API keeps nothing in memory. All state is in PostgreSQL.
- **Simple polling, no WebSockets.** A place that is a few seconds old is fine here.

More: [API and endpoints](backend/README.md) · [Web app](frontend/README.md) · [Decisions](docs/adr) · [Glossary](GLOSSARY.md)
