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

config = importlib.import_module("backend.config").config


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
      [data-testid="stHeader"] { background: transparent; }
      [data-testid="stSidebar"] {
        background: #191919;
        border-right: 1px solid var(--line);
      }
      [data-testid="stSidebar"] .stButton > button {
        border-color: transparent;
        text-align: left;
      }
      [data-testid="stSidebar"] .stButton > button:hover {
        border-color: var(--line);
      }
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
        st.session_state.pop("conversation_summaries", None)
        st.session_state.pop("conversation_total", None)
        st.session_state.pop("conversation_offset", None)
        st.session_state.pop("auth_error", None)
        return True

    if auth_result.get("status") == "signed_out":
        had_session = bool(st.session_state.get("id_token"))
        st.session_state.pop("id_token", None)
        st.session_state.pop("home_data", None)
        st.session_state.pop("chat_messages", None)
        st.session_state.pop("chat_thread_id", None)
        st.session_state.pop("conversation_summaries", None)
        st.session_state.pop("conversation_total", None)
        st.session_state.pop("conversation_offset", None)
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


def _create_conversation(id_token: str) -> tuple[dict[str, Any] | None, str | None]:
    """Create a server-owned conversation using the verified Firebase token."""
    try:
        response = httpx.post(
            f"{API_BASE_URL}/api/v1/conversations",
            headers={"Authorization": f"Bearer {id_token}"},
            json={},
            timeout=15.0,
        )
    except httpx.RequestError:
        return None, "Could not connect to the NyayaAI API. Check that FastAPI is running."

    if response.status_code == 401:
        return None, "Your sign-in session could not be verified. Please sign in again."
    if not response.is_success:
        return None, f"The NyayaAI API returned an error (HTTP {response.status_code})."
    try:
        result = response.json()
    except ValueError:
        return None, "The NyayaAI API returned an invalid response."
    if not isinstance(result, dict) or not isinstance(result.get("thread_id"), str):
        return None, "The NyayaAI API returned an invalid conversation."
    return result, None


def _request_conversations(
    id_token: str,
    *,
    offset: int = 0,
) -> tuple[list[dict[str, Any]] | None, int, str | None]:
    """Fetch one page of the signed-in user's conversation list."""
    try:
        response = httpx.get(
            f"{API_BASE_URL}/api/v1/conversations",
            headers={"Authorization": f"Bearer {id_token}"},
            params={"limit": 100, "offset": offset},
            timeout=15.0,
        )
    except httpx.RequestError:
        return None, 0, "Could not connect to the NyayaAI API. Check that FastAPI is running."

    if response.status_code == 401:
        return None, 0, "Your sign-in session could not be verified. Please sign in again."
    if not response.is_success:
        return None, 0, f"The NyayaAI API returned an error (HTTP {response.status_code})."
    try:
        result = response.json()
        conversations = result["conversations"]
        total = result["total"]
    except (KeyError, TypeError, ValueError):
        return None, 0, "The NyayaAI API returned an invalid conversation list."
    if not isinstance(conversations, list) or not isinstance(total, int):
        return None, 0, "The NyayaAI API returned an invalid conversation list."
    return [item for item in conversations if isinstance(item, dict)], total, None


def _request_conversation_history(
    id_token: str,
    thread_id: str,
) -> tuple[dict[str, Any] | None, str | None]:
    """Fetch one selected conversation and its checkpoint-backed history."""
    try:
        response = httpx.get(
            f"{API_BASE_URL}/api/v1/conversations/{thread_id}",
            headers={"Authorization": f"Bearer {id_token}"},
            timeout=30.0,
        )
    except httpx.RequestError:
        return None, "Could not connect to the NyayaAI API. Check that FastAPI is running."

    if response.status_code == 401:
        return None, "Your sign-in session could not be verified. Please sign in again."
    if response.status_code == 404:
        return None, "That conversation is no longer available."
    if not response.is_success:
        return None, f"The conversation API returned an error (HTTP {response.status_code})."
    try:
        result = response.json()
    except ValueError:
        return None, "The NyayaAI API returned an invalid conversation history."
    if not isinstance(result, dict) or not isinstance(result.get("messages"), list):
        return None, "The NyayaAI API returned an invalid conversation history."
    return result, None


def _display_message_content(content: Any) -> str:
    """Convert supported LangChain message content to readable chat text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\\n".join(
            block["text"]
            for block in content
            if isinstance(block, dict) and isinstance(block.get("text"), str)
        )
    return str(content)


def _messages_for_ui(history: dict[str, Any]) -> list[dict[str, str]]:
    """Translate public API roles into Streamlit chat-message roles."""
    messages = []
    for message in history.get("messages", []):
        if not isinstance(message, dict):
            continue
        role = {"human": "user", "ai": "assistant"}.get(message.get("role"))
        content = _display_message_content(message.get("content", ""))
        if role and content:
            messages.append({"role": role, "content": content})
    return messages


def _send_chat_message(id_token: str, message: str, thread_id: str) -> str:
    """Send a message to the streaming chat endpoint and collect its SSE output."""
    try:
        with httpx.stream(
            "POST",
            f"{API_BASE_URL}/api/v1/chat",
            headers={"Authorization": f"Bearer {id_token}"},
            json={"message": message, "thread_id": thread_id},
            timeout=httpx.Timeout(connect=10.0, read=120.0, write=10.0, pool=10.0),
        ) as response:
            if response.status_code == 401:
                raise RuntimeError(
                    "Your sign-in session could not be verified. Please sign in again."
                )
            if not response.is_success:
                raise RuntimeError(
                    f"The chat API returned an error (HTTP {response.status_code})."
                )
            if "text/event-stream" not in response.headers.get("content-type", ""):
                raise RuntimeError("The chat API returned an invalid response format.")

            answer_parts: list[str] = []
            event_name = "message"
            data_lines: list[str] = []

            def finish_event() -> None:
                nonlocal event_name, data_lines
                if event_name == "error":
                    raise RuntimeError("The chat API failed while generating a response.")
                if data_lines:
                    answer_parts.append("\n".join(data_lines))
                event_name = "message"
                data_lines = []

            for line in response.iter_lines():
                if not line:
                    finish_event()
                    continue
                if line.startswith(":"):
                    continue

                field, separator, value = line.partition(":")
                if separator and value.startswith(" "):
                    value = value[1:]
                if field == "event":
                    event_name = value
                elif field == "data":
                    data_lines.append(value)

            if data_lines or event_name != "message":
                finish_event()
            return "".join(answer_parts)
    except httpx.RequestError as error:
        raise RuntimeError(
            "Could not connect to the NyayaAI API. Check that FastAPI is running."
        ) from error


def _sign_out() -> None:
    st.session_state.pop("id_token", None)
    st.session_state.pop("home_data", None)
    st.session_state.pop("chat_messages", None)
    st.session_state.pop("chat_thread_id", None)
    st.session_state.pop("conversation_summaries", None)
    st.session_state.pop("conversation_total", None)
    st.session_state.pop("conversation_offset", None)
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

    if "conversation_summaries" not in st.session_state:
        with st.spinner("Loading your conversations…"):
            summaries, total, error = _request_conversations(id_token)
        if error or summaries is None:
            st.error(error or "Could not load your conversations.")
            return
        st.session_state["conversation_summaries"] = summaries
        st.session_state["conversation_total"] = total
        st.session_state["conversation_offset"] = len(summaries)

    if "chat_thread_id" not in st.session_state:
        summaries = st.session_state["conversation_summaries"]
        if summaries:
            conversation = summaries[0]
            history, error = _request_conversation_history(
                id_token,
                conversation["thread_id"],
            )
            if error or history is None:
                st.error(error or "Could not load conversation history.")
                return
            st.session_state["chat_thread_id"] = conversation["thread_id"]
            st.session_state["chat_messages"] = _messages_for_ui(history)
        else:
            with st.spinner("Starting a new conversation…"):
                conversation, error = _create_conversation(id_token)
            if error or conversation is None:
                st.error(error or "Could not create a conversation.")
                return
            st.session_state["chat_thread_id"] = conversation["thread_id"]
            st.session_state["chat_messages"] = []
            summaries, total, refresh_error = _request_conversations(id_token)
            if not refresh_error and summaries is not None:
                st.session_state["conversation_summaries"] = summaries
                st.session_state["conversation_total"] = total
                st.session_state["conversation_offset"] = len(summaries)

    with st.sidebar:
        st.markdown("### ⚖️ NyayaAI")
        if st.button("＋ New chat", key="new_conversation", use_container_width=True):
            with st.spinner("Starting a new conversation…"):
                conversation, error = _create_conversation(id_token)
            if error or conversation is None:
                st.error(error or "Could not create a conversation.")
            else:
                st.session_state["chat_thread_id"] = conversation["thread_id"]
                st.session_state["chat_messages"] = []
                summaries, total, refresh_error = _request_conversations(id_token)
                if not refresh_error and summaries is not None:
                    st.session_state["conversation_summaries"] = summaries
                    st.session_state["conversation_total"] = total
                    st.session_state["conversation_offset"] = len(summaries)
                st.rerun()

        st.markdown("#### Recent conversations")
        current_thread_id = st.session_state["chat_thread_id"]
        for conversation in st.session_state["conversation_summaries"]:
            thread_id = conversation.get("thread_id")
            if not isinstance(thread_id, str):
                continue
            title = conversation.get("title") or "New Chat"
            label = f"● {title}" if thread_id == current_thread_id else title
            if st.button(
                label,
                key=f"conversation_{thread_id}",
                use_container_width=True,
                type="primary" if thread_id == current_thread_id else "secondary",
            ) and thread_id != current_thread_id:
                history, error = _request_conversation_history(id_token, thread_id)
                if error or history is None:
                    st.error(error or "Could not load conversation history.")
                else:
                    st.session_state["chat_thread_id"] = thread_id
                    st.session_state["chat_messages"] = _messages_for_ui(history)
                    st.rerun()

        if st.session_state.get("conversation_offset", 0) < st.session_state.get(
            "conversation_total", 0
        ):
            if st.button("Load older conversations", use_container_width=True):
                offset = st.session_state.get("conversation_offset", 0)
                older, total, error = _request_conversations(id_token, offset=offset)
                if error or older is None:
                    st.error(error or "Could not load older conversations.")
                else:
                    known_ids = {
                        item.get("thread_id")
                        for item in st.session_state["conversation_summaries"]
                    }
                    st.session_state["conversation_summaries"].extend(
                        item for item in older if item.get("thread_id") not in known_ids
                    )
                    st.session_state["conversation_total"] = total
                    st.session_state["conversation_offset"] = offset + len(older)
                    st.rerun()

        st.divider()
        if st.button("Sign out", key="sign_out", use_container_width=True):
            _sign_out()

    st.markdown('<div class="home-brand">NyayaAI</div>', unsafe_allow_html=True)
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
                with st.spinner("Thinking…"):
                    answer = _send_chat_message(
                        id_token,
                        prompt,
                        st.session_state["chat_thread_id"],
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
                summaries, total, error = _request_conversations(id_token)
                if not error and summaries is not None:
                    st.session_state["conversation_summaries"] = summaries
                    st.session_state["conversation_total"] = total
                    st.session_state["conversation_offset"] = len(summaries)
                st.rerun()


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
