import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from urllib.parse import quote

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.store.postgres.aio import AsyncPostgresStore
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from config import Config, config


def get_database_url(settings: Config | None = None) -> str:
    """Build a PostgreSQL URL from the configured database settings."""
    settings = settings or config
    host = settings.database_host
    database_name = settings.database_name
    username = settings.database_user
    password = settings.database_password

    required = {
        "DATABASE_HOST": host,
        "DATABASE_NAME": database_name,
        "DATABASE_USER": username,
        "DATABASE_PASSWORD": password,
    }
    missing = [name for name, value in required.items() if not value]
    if missing:
        raise ValueError(f"Missing required database settings: {', '.join(missing)}")

    assert host is not None
    assert database_name is not None
    assert username is not None
    assert password is not None

    port = settings.database_port if settings.database_port is not None else 5432
    if not 1 <= port <= 65535:
        raise ValueError("DATABASE_PORT must be between 1 and 65535")

    if ":" in host and not host.startswith("["):
        host = f"[{host}]"

    return (
        f"postgresql://{quote(username, safe='')}:{quote(password, safe='')}"
        f"@{host}:{port}/{quote(database_name, safe='')}"
    )


@asynccontextmanager
async def get_database_pool(
    settings: Config | None = None,
) -> AsyncIterator[AsyncConnectionPool]:
    """Open a shared async pool configured for LangGraph PostgreSQL backends."""
    pool = AsyncConnectionPool(
        conninfo=get_database_url(settings),
        kwargs={
            "autocommit": True,
            "prepare_threshold": 0,
            "row_factory": dict_row,
        },
        min_size=1,
        max_size=10,
        open=False,
    )
    async with pool:
        await pool.wait()
        yield pool


