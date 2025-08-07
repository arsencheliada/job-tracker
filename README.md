# Job Search Board

A personal board for a job search: every application is a card that moves from "Wishlist" to "Offer", with reminders for the next step and honest funnel numbers.

**Stack:** Django 6 · Django REST Framework · PostgreSQL (SQLite locally) · React 19 + MobX + TypeScript + Vite · Docker Compose · pytest

## Features

- Kanban board with drag and drop between and within columns (native HTML5 drag events, no library)
- Card details in a side drawer: salary range, remote, source, link, notes, next step with a date
- **Follow-up reminder:** an application waiting in Applied / Screening / Interview for 14 days gets a "follow up" badge
- "Next steps" list for overdue and upcoming actions (next 3 days)
- Funnel: how many applications reached each stage, conversion between stages, average days to the first reply
- Search across company, role and notes, CSV export

## Design notes

**Stage history instead of a status field alone.** Every move writes a `StageChange` row. The funnel counts applications that *reached* a stage, not the ones that are in it now, so an application rejected after an interview still counts as "reached interview". Without history the funnel would get worse every time someone said no. Reaching a later stage counts the earlier ones too (an offer straight from a referral still "applied").

**Stage changes only through `/move/`.** `PATCH` refuses to change `stage`, so history cannot be skipped by accident.

**Card order.** `move` takes a target column and index, locks the card row, inserts it into the column and renumbers the column densely (1, 2, 3…) with one `bulk_update`. The frontend moves the card optimistically, then reloads the server's numbering.

**MobX store.** One `BoardStore` class (`makeAutoObservable`): state is plain fields, columns, filtering, stale count and the selected card are computed getters, components are `observer`s. Async results are applied with `runInAction`.

A database `CheckConstraint` keeps `salary_max >= salary_min`, and the serializer checks the same rule to give a readable error.

## Run with Docker

```bash
docker compose up --build
```

- Frontend: http://localhost:5173
- API: http://localhost:8000/api/

8 demo applications with a realistic history are created on start.

## Run locally

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_jobs
python manage.py runserver

cd frontend        # second terminal
npm install
npm run dev
```

## Tests

```bash
cd backend
pytest
```

16 tests: creation defaults, applied date, salary rules, stage only via move, history, ordering inside and across columns (dense positions, index clamping), stale detection, funnel from history, skipped stages, average reply time, upcoming actions, search and filters, CSV, seed data.

## API

| Method | Path | Description |
| --- | --- | --- |
| `GET/POST` | `/api/applications/` | List (`?stage=`, `?remote=`, `?source=`, `?search=`) / create |
| `GET/PATCH/DELETE` | `/api/applications/{id}/` | Detail with stage history / edit / delete |
| `POST` | `/api/applications/{id}/move/` | `{ stage, index? }` |
| `GET` | `/api/applications/export/` | CSV |
| `GET` | `/api/stats/` | Funnel, conversions, average days to first reply |
| `GET` | `/api/upcoming/` | Next steps due within 3 days, overdue included |

## With more time

- Accounts, so the board is not single-user
- Contacts per application (recruiter, hiring manager) and email templates for follow-ups
- Import a vacancy from a link (title and company parsed from the page)
