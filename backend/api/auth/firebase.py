import firebase_admin
from firebase_admin import auth, credentials
from firebase_admin.exceptions import FirebaseError

from backend.config import config


def initialize_firebase():
    try:
        firebase_admin.get_app()
    except ValueError:
        if not config.firebase_project_id or not config.firebase_service_account_path:
            raise RuntimeError("Firebase configuration is missing")

        credential = credentials.Certificate(config.firebase_service_account_path)

        firebase_admin.initialize_app(
            credential,
            {"projectId": config.firebase_project_id},
        )


def verify_firebase_token(token: str) -> dict:
    """_summary_

    Args:
        token (str): _description_

    Returns:
        dict: _description_
    """
    return auth.verify_id_token(token, check_revoked=True)
