"""Streamlit sign-in page and authenticated FastAPI home view."""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path
from typing import Any
from uuid import uuid4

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
      :root {
        color-scheme: dark;
        --page: #212121;
        --surface: #2f2f2f;
        --surface-hover: #3a3a3a;
        --ink: #ececec;
        --muted: #a0a0a0;
        --line: #424242;
      }
      [data-testid="stAppViewContainer"],
      [data-testid="stMain"],
      [data-testid="stMainBlockContainer"] {
        background: var(--page);
        color: var(--ink);
      }
      [data-testid="stHeader"], [data-testid="stToolbar"] { visibility: hidden; }
      [data-testid="stMainBlockContainer"] {
        max-width: 900px;
        padding: 1rem 1.25rem 8rem;
      }
      .home-brand {
        color: var(--ink);
        font-size: 1.15rem;
        font-weight: 700;
        letter-spacing: -.04em;
      }
      [data-testid="stChatMessage"] {
        border: 0;
        border-radius: 18px;
        color: var(--ink);
        margin: .4rem auto;
        max-width: 790px;
        padding: 1rem 1.15rem;
      }
      [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
        background: var(--surface);
      }
      [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] {
        color: var(--ink);
        line-height: 1.7;
      }
      [data-testid="stChatInput"] {
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 24px;
        box-shadow: 0 4px 18px rgba(0, 0, 0, .18);
        margin: 0 auto;
        max-width: 850px;
      }
      [data-testid="stChatInput"] textarea {
        color: var(--ink);
        padding: .8rem .35rem;
      }
      [data-testid="stChatInput"] textarea::placeholder { color: var(--muted); }
      .stButton > button {
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 14px;
        color: var(--ink);
        min-height: 2.7rem;
        transition: background .15s ease, border-color .15s ease;
      }
      .stButton > button:hover {
        background: var(--surface-hover);
        border-color: #5a5a5a;
        color: var(--ink);
      }
      [data-testid="stCaptionContainer"] { color: var(--muted); }
      @media (max-width: 520px) {
        [data-testid="stMainBlockContainer"] { padding: .8rem 1rem 7rem; }
        [data-testid="stChatMessage"] { padding: .8rem .65rem; }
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
        st.session_state.pop("chat_messages", None)
        st.session_state.pop("chat_thread_id", None)
        st.session_state.pop("auth_error", None)
        return True

    if auth_result.get("status") == "signed_out":
        had_session = bool(st.session_state.get("id_token"))
        st.session_state.pop("id_token", None)
        st.session_state.pop("home_data", None)
        st.session_state.pop("chat_messages", None)
        st.session_state.pop("chat_thread_id", None)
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


def _stream_chat_response(message: str, thread_id: str):
    """Yield text chunks from the FastAPI server-sent event response."""
    try:
        with httpx.stream(
            "POST",
            f"{API_BASE_URL}/api/v1/chat",
            json={"message": message, "thread_id": thread_id},
            timeout=httpx.Timeout(connect=10.0, read=None, write=10.0, pool=10.0),
        ) as response:
            if not response.is_success:
                raise RuntimeError(
                    f"The chat API returned an error (HTTP {response.status_code})."
                )

            for line in response.iter_lines():
                if line.startswith("data:"):
                    chunk = line[5:].removeprefix(" ")
                    if chunk:
                        yield chunk
    except httpx.RequestError as error:
        raise RuntimeError(
            "Could not connect to the NyayaAI chat API. Check that FastAPI is running."
        ) from error


def _sign_out() -> None:
    st.session_state.pop("id_token", None)
    st.session_state.pop("home_data", None)
    st.session_state.pop("chat_messages", None)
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

    if "chat_messages" not in st.session_state:
        st.session_state["chat_messages"] = []
    if "chat_thread_id" not in st.session_state:
        st.session_state["chat_thread_id"] = str(uuid4())

    brand, actions = st.columns([5, 2], vertical_alignment="center")
    with brand:
        st.markdown('<div class="home-brand">⚖️ NyayaAI</div>', unsafe_allow_html=True)
    with actions:
        new_chat, sign_out = st.columns(2)
        with new_chat:
            if st.button("New chat", key="clear_chat", use_container_width=True):
                st.session_state["chat_messages"] = []
                st.session_state["chat_thread_id"] = str(uuid4())
        with sign_out:
            if st.button("Sign out", key="sign_out", use_container_width=True):
                _sign_out()

    for message in st.session_state["chat_messages"]:
        avatar = "⚖️" if message["role"] == "assistant" else "👤"
        with st.chat_message(message["role"], avatar=avatar):
            st.markdown(message["content"])

    prompt = st.chat_input("Message NyayaAI…")

    if prompt:
        st.session_state["chat_messages"].append(
            {"role": "user", "content": prompt}
        )
        with st.chat_message("user", avatar="👤"):
            st.markdown(prompt)

        with st.chat_message("assistant", avatar="⚖️"):
            try:
                answer = st.write_stream(
                    _stream_chat_response(prompt, st.session_state["chat_thread_id"])
                )
            except RuntimeError as error:
                st.error(str(error))
            else:
                if not answer:
                    answer = "I couldn't produce a response. Please try again."
                    st.info(answer)
                st.session_state["chat_messages"].append(
                    {"role": "assistant", "content": answer}
                )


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
