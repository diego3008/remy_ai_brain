---
project: remy_api
covers: [src/api/routes/_common.py, src/api/routes/__init__.py, src/schemas/base.py, src/schemas/__init__.py, src/models/__init__.py, src/models/base.py]
commit: f6f3b6b
taken: 2026-11-24
---

# Shared CRUD conventions

Every resource (businesses, menus, dishes, customers, orders, conversations) follows the same shape and uses the same helpers. Read this before adding or changing a route.

## Endpoint shape

All routes are mounted under `/api/v1` (`api_router` in `src/api/routes/__init__.py`, which includes one router per resource). Each resource is an `APIRouter(prefix="/<plural>", tags=["<Plural>"])`:

| Method and path | Behavior |
|---|---|
| `GET ""` | List, ordered, filters as optional query parameters, paginated |
| `POST ""` | Create, returns 201 |
| `GET /{id}` | One row, 404 if missing |
| `PATCH /{id}` | Partial update |
| `DELETE /{id}` | 204 |

Errors are `HTTPException` with a plain-English `detail`, for example `"Dish 3 not found"`.

## Helpers (`src/api/routes/_common.py`)

- `SessionDep`: `Annotated[AsyncSession, Depends(get_session)]`.
- `PaginationDep`: `offset >= 0` (default 0) and `limit` 1 to 200 (default 50). **A caller that wants more than 200 rows must page.**
- `get_or_404(session, Model, id, *options)`: 404 with `"<Model> <id> not found"`.
- `commit_or_409(session)`: commits, and turns an `IntegrityError` (unique, foreign key, check) into a rolled-back **409** whose detail includes the database message.
- `delete_or_404(session, Model, id)`: a Core `DELETE`, not `session.delete`. The database's `ON DELETE CASCADE` or `RESTRICT` rules decide what happens, and a RESTRICT violation becomes 409. 404 if no row matched.
- `apply_updates(obj, payload)`: PATCH semantics through `model_dump(exclude_unset=True)`. An explicit `null` on a NOT NULL column returns 422 instead of reaching the database. Returns the dict of changes; routes only commit when it is non-empty.

## Schemas (`src/schemas/`)

Per resource: `<Name>Create(BaseModel)`, `<Name>Update(BaseModel)` (every field optional), `<Name>Read(ORMModel)`. `ORMModel` sets `from_attributes=True`. New schemas must be exported from `src/schemas/__init__.py`.

## Models (`src/models/`)

- SQLAlchemy 2.0 typed style (`Mapped`, `mapped_column`), with `from __future__ import annotations` and `TYPE_CHECKING` imports for relationships.
- `Base`, `TimestampMixin` (server-side `created_at` and `updated_at`) and `Money = Numeric(10, 2)` live in `base.py`.
- Constraints are named explicitly (`ck_...`, `uq_...`, `ix_...`). Enums are stored by value through `_enum(EnumCls, "pg_enum_name")` (see `orders.md`).
- **Legacy exceptions:** `Businesses` and `Conversations` have no `TimestampMixin` and no server-side timestamp defaults, so their routes set `func.now()` themselves.
- New models must be exported from `src/models/__init__.py`, or Alembic autogenerate will not see them.

## Async rules

No lazy loading. Eager-load relationships with `selectinload` (see `_load_order` in `orders.md`), re-fetch after commit before returning, and keep `expire_on_commit=False` (`config-and-db.md`).

## Adding a resource

1. Model in `src/models/`, export it, then `uv run alembic revision --autogenerate -m "..."`.
2. `Create`, `Update` and `Read` schemas, exported.
3. A router using these helpers, registered in `src/api/routes/__init__.py`.
4. Tests in `tests/`, run with `uv run pytest`.
