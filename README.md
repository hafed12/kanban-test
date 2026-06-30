# Kanban Board

A fullstack Kanban-style task board built with FastAPI + React.

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and Docker Compose v2
- (For local dev only) Python 3.12+, Node 20+

## Running with Docker

```bash
docker-compose up --build
```

| Service  | URL                    |
|----------|------------------------|
| Frontend | http://localhost:5173  |
| Backend  | http://localhost:8000  |
| API Docs | http://localhost:8000/docs |

Migrations run automatically on backend startup (`alembic upgrade head`).

## Running migrations manually

```bash
docker-compose run --rm backend alembic upgrade head
# or to create a new migration after model changes:
docker-compose run --rm backend alembic revision --autogenerate -m "description"
```

## Running backend tests

```bash
# Inside the backend container
docker-compose run --rm backend pytest

# Locally (requires Python deps installed)
cd backend
pip install -r requirements.txt
pytest
```

## Running frontend tests

```bash
cd frontend
npm install
npm test
```

## Architecture decisions

### Position-based ordering

Lists and tasks each carry an integer `position` column. When an item moves,
the service shifts the positions of affected siblings in a single bulk UPDATE
rather than rewriting the whole sequence. This keeps the logic O(n) in the
worst case but typically touches only a small contiguous range, and avoids
floating-point drift problems common with "gap" strategies.

On drag-end the frontend sends a `PATCH /tasks/{id}` with the new `position`
(and optionally a new `list_id` for cross-list transfers). A single endpoint
handles both reorder-within-list and transfer-between-lists — the service
detects which case applies by comparing `list_id`.

### Thin routers, fat services

Route handlers in `routers/` only parse the HTTP request, call a service
function, and return the response. All business logic — ownership validation,
position math, cascade effects — lives in `services/`. This makes the logic
unit-testable without an HTTP layer and keeps routers readable at a glance.

### Ownership as 404

When a user requests a resource they don't own, the API returns 404 rather
than 403. This avoids leaking the existence of other users' resources.

### State management

The frontend uses a single Zustand store (`useStore`) as the single source
of truth. Components read from the store and dispatch actions; they don't
manage their own remote-data state. Optimistic local updates (for drag-and-
drop) are applied immediately and then reconciled with the server response.
