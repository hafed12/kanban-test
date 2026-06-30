# Kanban Board

A fullstack Kanban-style task board built with FastAPI, React, and PostgreSQL. Supports multiple boards with real-time collaboration, drag-and-drop reordering, role-based access control, per-list sort orders, task priorities, and dark/light mode.

## Tech Stack

| Layer     | Technology                                      |
|-----------|-------------------------------------------------|
| Backend   | Python 3.12, FastAPI, SQLAlchemy 2 (async), Alembic |
| Frontend  | React 18, TypeScript, Zustand, @dnd-kit, Vite  |
| Database  | PostgreSQL 16                                   |
| Realtime  | WebSockets (per-board broadcast)               |
| Dev       | Docker Compose                                  |

## Features

- **Boards** — create multiple boards, each with an optional project code
- **Lists & tasks** — add, rename, and delete lists; create tasks with name, description, priority, importance, estimated hours, story points, and due date
- **Task numbers** — auto-incremented per board in `PROJECT-001` format
- **Drag and drop** — reorder tasks within a list, move them between lists, and reorder lists (smooth overlay with visual lift)
- **Per-list sort order** — choose when creating a list: by creation order, priority, importance, or priority + importance combined
- **Priority & importance** — scale of 1 (low) to 5 (high); P5 tasks pulse red as a visual alert
- **Real-time sync** — changes from any tab/user are broadcast via WebSocket and reflected instantly
- **Search** — filter tasks by name across all lists on the current board
- **Collaboration** — invite members by email; roles: Owner, Member (read/write tasks), Viewer (read-only)
- **Dark / light mode** — toggle in the board header; preference persisted in localStorage
- **Animations** — spring-scale modals, staggered list/card entrance, drag-lift overlay, hover effects

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and Docker Compose v2
- (For local dev only) Python 3.12+, Node 20+

## Running with Docker

```bash
docker compose up --build
```

| Service  | URL                       |
|----------|---------------------------|
| Frontend | http://localhost:5173     |
| Backend  | http://localhost:8000     |
| API Docs | http://localhost:8000/docs |

Migrations run automatically on backend startup.

## Running migrations manually

```bash
docker compose exec backend alembic upgrade head
```

## Running tests

**Backend**
```bash
docker compose exec backend pytest
```

**Frontend**
```bash
docker compose exec frontend npm run test
```

## Architecture decisions

### Position-based ordering

Lists and tasks each carry an integer `position` column. When an item moves,
the service shifts the positions of affected siblings in a single bulk UPDATE
rather than rewriting the whole sequence. This keeps the logic O(n) in the
worst case but typically touches only a small contiguous range, and avoids
floating-point drift problems common with gap strategies.

On drag-end the frontend sends a `PATCH /tasks/{id}` with the new `position`
(and optionally a new `list_id` for cross-list transfers). A single endpoint
handles both reorder-within-list and transfer-between-lists — the service
detects which case by comparing `list_id`.

### Per-list dynamic sort

Each list stores a `sort_order` column (`creation` / `priority` / `importance`
/ `combined`). Tasks are loaded from the DB in position order (insertion order)
and re-sorted in memory by the service layer before serialization — no extra
query, no DB write. This keeps drag-and-drop position writes simple while
allowing flexible display ordering.

### Thin routers, fat services

Route handlers only parse the HTTP request, call a service function, and return
the response. All business logic — access control, position math, cascade
effects — lives in `services/`. This keeps routers readable and makes the logic
unit-testable without an HTTP layer.

### Ownership as 404

When a user requests a resource they cannot access, the API returns 404 rather
than 403. This avoids leaking the existence of other users' boards and tasks.

### State management

The frontend uses a single Zustand store as the single source of truth.
Components read from the store and dispatch actions; they don't manage their
own remote-data state. Optimistic local updates (for drag-and-drop reordering)
are applied immediately to avoid snap-back flicker, then reconciled with the
server response.

### Real-time collaboration

Each board has a WebSocket endpoint. Every mutating API call broadcasts a
`{"type": "refresh"}` message to all connected clients for that board, which
triggers a full list re-fetch. Simple and reliable without per-event diffing.
