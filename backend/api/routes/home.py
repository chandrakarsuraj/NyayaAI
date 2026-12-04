from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin.exceptions import FirebaseError

from backend.api.auth.firebase import verify_firebase_token

router = APIRouter(tags=["Home"])

security = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
) -> dict[str, Any]:
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication token is required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        return verify_firebase_token(credentials.credentials)
    except (FirebaseError, ValueError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None


@router.get("/home")
async def home(user: Annotated[dict[str, Any], Depends(get_current_user)]):
    return {
        "message": "Welcome to NyayaAI",
        "user": {
            "uid": user["uid"],
            "email": user.get("email"),
        },
    }
