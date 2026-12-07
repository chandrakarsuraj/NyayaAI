# Datamodel Specification – NyayaAI

## 1. Purpose

The `datamodel` module manages NyayaAI's application database, including SQLAlchemy models, database connections, and schema migrations.

PostgreSQL is the primary application database.

## 2. Technology Stack

- PostgreSQL – Relational database
- SQLAlchemy – ORM and database models
- Alembic – Database schema migrations
- AsyncPG – Asynchronous PostgreSQL driver
- Psycopg – LangGraph persistence connection support

## 3. Database Models

All application database models must be defined in:

`datamodel/public.py`

All application tables must belong to the PostgreSQL `public` schema.

### Users

Stores application user information.

Fields:
- `id` – UUID, primary key
- `firebase_uid` – Unique Firebase user identifier
- `email` – User email
- `created_at` – Account creation timestamp
- `updated_at` – Last update timestamp

### Conversations

Stores conversation metadata for the authenticated user.

Fields:
- `id` – UUID, primary key; also used as LangGraph `thread_id`
- `user_id` – Foreign key referencing users
- `title` – Conversation title
- `is_archived` – Archive status
- `created_at` – Conversation creation timestamp
- `updated_at` – Last update timestamp

A user can have multiple conversations.

Deleting a user should cascade-delete their conversations.

## 4. Conversation Persistence

NyayaAI uses LangGraph persistence for chat history.

- LangGraph Checkpointer manages conversation state and messages.
- The conversation UUID is used as the LangGraph `thread_id`.
- The application `conversations` table stores conversation metadata.
- No separate application messages table is required initially.
- Every conversation must belong to an authenticated user.
- Conversation ownership must be validated before reading or updating its state.

## 5. LangGraph Persistence

LangGraph persistence is managed independently from SQLAlchemy application models.

- `AsyncPostgresSaver` manages checkpoint persistence.
- `AsyncPostgresStore` manages long-term memory.
- LangGraph creates and manages its own internal tables.
- LangGraph persistence tables must not be included in Alembic migrations.

## 6. Alembic Migrations

Alembic manages application database schema changes.

Responsibilities:
- Generate migrations from SQLAlchemy models.
- Apply migrations to PostgreSQL.
- Track applied migration versions.
- Preserve existing application data during schema changes.

Configuration:

`datamodel/alembic.ini`

Migration directory:

`datamodel/alembic/`

Commands:

Generate migration:
```bash
uv run alembic -c datamodel/alembic.ini revision --autogenerate -m "migration description"
```

Apply migration:
```bash
uv run alembic -c datamodel/alembic.ini upgrade head
```

Do not use `Base.metadata.create_all()` as a replacement for Alembic migrations.

## 7. Database Connection Management

- Database configuration must be loaded from environment variables.
- Never hardcode database credentials.
- Use asynchronous database connections.
- Reuse connection pools instead of creating connections per request.
- Manage SQLAlchemy and LangGraph connection pools through application lifecycle management.

## 8. Project Structure

```text
datamodel/
├── __init__.py
├── base.py
├── database.py
├── public.py
├── alembic.ini
└── alembic/
    ├── env.py
    ├── script.py.mako
    └── versions/
```

## 9. Engineering Rules

1. All application SQLAlchemy models belong in `public.py`.
2. All application tables must use the PostgreSQL `public` schema.
3. Use SQLAlchemy `Column()` declarations.
4. Use UUID primary keys.
5. Use foreign keys and appropriate indexes.
6. Use Alembic for every application schema change.
7. Never manually modify LangGraph internal tables.
8. Never expose database credentials in source control.
9. Enforce user-level data ownership at the application layer.
10. Avoid storing duplicate conversation messages in application tables.