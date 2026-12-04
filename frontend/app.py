"""Streamlit sign-in page and authenticated FastAPI home view."""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path
from typing import Any

import httpx
import streamlit as st
import streamlit.components.v1 as components

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

config = importlib.import_module("config").config


API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")
AUTH_COMPONENT_PATH = Path(__file__).resolve().parent / "google_auth_component"
google_auth_component = components.declare_component(
    "nyaya_google_auth", path=str(AUTH_COMPONENT_PATH)
)

st.set_page_config(
    page_title="NyayaAI | Legal research, made clearer",
    page_icon="⚖️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
      [data-testid="stAppViewContainer"] {
        background:
          radial-gradient(ellipse at 50% 7%, rgba(220, 198, 151, .20), transparent 40%),
          #f7f6f2;
      }
      [data-testid="stHeader"], [data-testid="stToolbar"] { visibility: hidden; }
      [data-testid="stMainBlockContainer"] { padding: 8vh 1rem 3rem; }
      .home-brand { color: #172f3b; font-weight: 700; letter-spacing: -.03em; }
      @media (max-width: 520px) {
        [data-testid="stMainBlockContainer"] { padding-top: 5vh; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)


def _firebase_web_config() -> dict[str, str]:
    """Return the public Firebase web-app settings required by the browser SDK."""
    return {
        "apiKey": config.firebase_api_key or "",
        "authDomain": config.firebase_auth_domain or "",
        "projectId": config.firebase_project_id or "",
        "appId": config.firebase_app_id or "",
        "messagingSenderId": config.firebase_messaging_sender_id or "",
    }


def _render_auth_component(show_ui: bool) -> Any:
    """Keep the browser Firebase listener active, even on the signed-in page."""
    firebase_config = _firebase_web_config()
    required_settings = ("apiKey", "authDomain", "projectId", "appId")
    if any(not firebase_config[name] for name in required_settings):
        return None

    return google_auth_component(
        firebase_config=firebase_config,
        auth_reset_id=st.session_state.get("auth_reset_id", 0),
        show_ui=show_ui,
        key="google_auth",
        default=None,
    )


def _apply_auth_result(auth_result: Any) -> bool:
    """Apply a current browser auth event; return whether the page must rerun."""
    if not isinstance(auth_result, dict):
        return False

    current_reset_id = st.session_state.get("auth_reset_id", 0)
    if auth_result.get("auth_reset_id") != current_reset_id:
        return False

    if auth_result.get("error"):
        st.session_state["auth_error"] = auth_result["error"]
        return False

    id_token = auth_result.get("id_token")
    if isinstance(id_token, str) and id_token:
        if id_token == st.session_state.get("id_token"):
            return False
        st.session_state["id_token"] = id_token
        st.session_state.pop("home_data", None)
        st.session_state.pop("auth_error", None)
        return True

    if auth_result.get("status") == "signed_out":
        had_session = bool(st.session_state.get("id_token"))
        st.session_state.pop("id_token", None)
        st.session_state.pop("home_data", None)
        return had_session

    return False


def _request_home(id_token: str) -> tuple[dict[str, Any] | None, str | None]:
    """Call the protected FastAPI home endpoint with the Firebase ID token."""
    try:
        response = httpx.get(
            f"{API_BASE_URL}/api/v1/home",
            headers={"Authorization": f"Bearer {id_token}"},
            timeout=15.0,
        )
    except httpx.RequestError:
        return (
            None,
            "Could not connect to the NyayaAI API. Check that FastAPI is running.",
        )

    if response.status_code == 401:
        return None, "Your sign-in session could not be verified. Please sign in again."
    if not response.is_success:
        return None, f"The NyayaAI API returned an error (HTTP {response.status_code})."

    try:
        result = response.json()
    except ValueError:
        return None, "The NyayaAI API returned an invalid response."

    if not isinstance(result, dict):
        return None, "The NyayaAI API returned an invalid response."
    return result, None


def _sign_out() -> None:
    st.session_state.pop("id_token", None)
    st.session_state.pop("home_data", None)
    st.session_state.pop("auth_error", None)
    st.session_state["auth_reset_id"] = st.session_state.get("auth_reset_id", 0) + 1
    st.rerun()


def _show_signed_in_home(id_token: str) -> None:
    auth_result = _render_auth_component(show_ui=False)
    if _apply_auth_result(auth_result):
        st.rerun()

    if "home_data" not in st.session_state:
        with st.spinner("Opening your NyayaAI workspace…"):
            home, error = _request_home(id_token)
        if error:
            if "sign in again" in error:
                st.session_state.pop("id_token", None)
                st.session_state["auth_reset_id"] = (
                    st.session_state.get("auth_reset_id", 0) + 1
                )
                st.session_state["auth_error"] = error
                st.rerun()
            st.error(error)
            if st.button("Try again"):
                st.rerun()
            if st.button("Sign out"):
                _sign_out()
            return
        st.session_state["home_data"] = home

    home = st.session_state["home_data"]
    with st.container(border=True):
        left, right = st.columns([4, 1], vertical_alignment="center")
        with left:
            st.markdown(
                '<div class="home-brand">⚖️ NyayaAI</div>', unsafe_allow_html=True
            )
        with right:
            if st.button("Sign out", key="sign_out"):
                _sign_out()

        st.title("Your legal research workspace")
        st.write(home.get("message", "Welcome to NyayaAI"))
        user = home.get("user")
        if isinstance(user, dict) and user.get("email"):
            st.caption(f"Signed in as {user['email']}")


def _show_auth_page() -> None:
    firebase_config = _firebase_web_config()
    required_settings = ("apiKey", "authDomain", "projectId", "appId")
    missing = [name for name in required_settings if not firebase_config[name]]

    if missing:
        with st.container(border=True):
            st.markdown("## ⚖️ NyayaAI")
            st.write("Thoughtful legal research, grounded in trusted sources.")
            st.warning(
                "Google sign-in is not configured yet. Set FIREBASE_API_KEY, "
                "FIREBASE_AUTH_DOMAIN, FIREBASE_PROJECT_ID, and FIREBASE_APP_ID."
            )
    else:
        auth_result = _render_auth_component(show_ui=True)
        if _apply_auth_result(auth_result):
            st.rerun()

    auth_error = st.session_state.get("auth_error")
    if auth_error:
        st.error(auth_error)


if st.session_state.get("id_token"):
    _show_signed_in_home(st.session_state["id_token"])
else:
    _show_auth_page()
