"""Dependencies that bind Firebase identities to application users."""

import logging
from typing import Annotated, Any

from fastapi import Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.routes.home import get_current_user
from backend.database.session import get_db_session
from datamodel.models.public import User

logger = logging.getLogger(__name__)


async def get_authenticated_db_user(
    claims: Annotated[dict[str, Any], Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> User:
    """Resolve/provision the DB user using only the verified Firebase UID."""
    firebase_uid = claims.get("uid")
    if not isinstance(firebase_uid, str) or not firebase_uid:
        raise HTTPException(status_code=401, detail="Invalid authentication token")

    email = claims.get("email")
    if not isinstance(email, str):
        email = None

    insert_stmt = pg_insert(User).values(firebase_uid=firebase_uid, email=email)
    updates: dict[str, Any] = {"updated_at": func.now()}
    if email is not None:
        updates["email"] = insert_stmt.excluded.email

    statement = (
        insert_stmt.on_conflict_do_update(
            index_elements=[User.firebase_uid],
            set_=updates,
        )
        .returning(User)
    )
    try:
        user = (await session.scalars(statement)).one()
        await session.commit()
    except SQLAlchemyError as error:
        original_error = getattr(error, "orig", None)
        logger.error(
            "Authenticated DB user resolution failed: error_type=%s sqlstate=%s",
            type(original_error).__name__ if original_error is not None else type(error).__name__,
            getattr(original_error, "sqlstate", None)
            or getattr(original_error, "pgcode", None),
        )
        await session.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to resolve authenticated user",
        ) from None
    return user
