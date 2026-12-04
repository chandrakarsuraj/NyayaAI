from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin.exceptions import FirebaseError

from backend.api.auth.firebase import verify_firebase_token

router = APIRouter(tags=["Home"])

security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    try:
        return verify_firebase_token(credentials.credentials)

    except (FirebaseError, ValueError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired authentication token",
        )


@router.get("/home")
async def home(user: dict = Depends(get_current_user)):
    return {
        "message": "Welcome to NyayaAI",
        "user": {
            "uid": user["uid"],
            "email": user.get("email"),
        },
    }
