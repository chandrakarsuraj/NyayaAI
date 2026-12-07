"""Dependencies that bind Firebase identities to application users."""

from typing import Annotated, Any

from backend.api.routes.home import get_current_user
from backend.database.session import get_db_session
from datamodel.models.public import User
from fastapi import Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession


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
    except SQLAlchemyError:
        await session.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to resolve authenticated user",
        ) from None
    return user
