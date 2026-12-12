from collections.abc import AsyncIterator
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from backend.api.auth.dependencies import get_authenticated_db_user
from backend.api.routes.conversations import router as conversations_router
from backend.api.routes.llm_chat import router as chat_router
from backend.database.session import get_db_session
from datamodel.models.public import Conversation, User
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage


class FakeScalars:
    def __init__(self, values):
        self.values = values

    def all(self):
        return self.values


class FakeSession:
    def __init__(self, *, scalar_results=(), scalars_results=()):
        self.scalar_results = list(scalar_results)
        self.scalars_results = list(scalars_results)
        self.statements = []
        self.added = []
        self.commit_count = 0
        self.rollback_count = 0

    async def scalar(self, statement):
        self.statements.append(statement)
        if not self.scalar_results:
            return None
        return self.scalar_results.pop(0)

    async def scalars(self, statement):
        self.statements.append(statement)
        if not self.scalars_results:
            return FakeScalars([])
        return FakeScalars(self.scalars_results.pop(0))

    def add(self, value):
        self.added.append(value)

    async def commit(self):
        self.commit_count += 1
        now = datetime.now(UTC)
        for value in self.added:
            if isinstance(value, Conversation):
                value.id = value.id or uuid4()
                value.created_at = value.created_at or now
                value.updated_at = value.updated_at or now

    async def refresh(self, _value):
        return None

    async def rollback(self):
        self.rollback_count += 1


class FakeAgent:
    def __init__(self):
        self.ainvoke = AsyncMock()
        self.aget_state = AsyncMock()
        self.streamed = []

    async def astream(self, *args, **kwargs):
        self.streamed.append((args, kwargs))
        yield AIMessage(content="streamed response"), {}


def _user(user_id: UUID | None = None) -> User:
    return User(
        id=user_id or uuid4(),
        firebase_uid=f"firebase-{user_id or 'user'}",
        email="person@example.test",
    )


def _conversation(user: User, *, conversation_id: UUID | None = None, deleted=False):
    now = datetime.now(UTC)
    return Conversation(
        id=conversation_id or uuid4(),
        user_id=user.id,
        title="A conversation",
        is_archived=False,
        is_deleted=deleted,
        created_at=now,
        updated_at=now,
    )


def _client(
    session: FakeSession,
    *,
    user: User | None = None,
    agent: FakeAgent | None = None,
    authenticate=True,
) -> TestClient:
    app = FastAPI()
    app.include_router(conversations_router, prefix="/api/v1")
    app.include_router(chat_router, prefix="/api/v1")
    app.state.legal_agent = agent or FakeAgent()

    async def override_session() -> AsyncIterator[FakeSession]:
        yield session

    app.dependency_overrides[get_db_session] = override_session
    if authenticate:
        assert user is not None
        app.dependency_overrides[get_authenticated_db_user] = lambda: user
    return TestClient(app)


def test_user_can_create_conversation() -> None:
    user = _user()
    session = FakeSession()
    with _client(session, user=user) as client:
        response = client.post("/api/v1/conversations", json={"title": "  New matter  "})

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "New matter"
    assert body["conversation_id"] == body["thread_id"]
    assert session.added[0].user_id == user.id


def test_user_can_list_only_active_conversations_in_updated_order() -> None:
    user = _user()
    latest = _conversation(user)
    earlier = _conversation(user)
    session = FakeSession(
        scalar_results=[2],
        scalars_results=[[latest, earlier]],
    )
    with _client(session, user=user) as client:
        response = client.get("/api/v1/conversations?limit=10&offset=0")

    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert [item["thread_id"] for item in response.json()["conversations"]] == [
        str(latest.id),
        str(earlier.id),
    ]
    compiled = str(session.statements[0]) + str(session.statements[1])
    assert "user_id" in compiled
    assert "is_deleted" in compiled
    assert "updated_at DESC" in compiled


def test_user_can_retrieve_complete_human_and_ai_history() -> None:
    user = _user()
    conversation = _conversation(user)
    session = FakeSession(scalar_results=[conversation])
    agent = FakeAgent()
    agent.aget_state.return_value = SimpleNamespace(
        values={
            "messages": [
                HumanMessage(
                    content="Question",
                    id="human-1",
                    additional_kwargs={"timestamp": "2026-01-02T03:04:05Z"},
                ),
                AIMessage(content="Answer", id="ai-1"),
                ToolMessage(content="internal", tool_call_id="call-1"),
            ]
        }
    )

    with _client(session, user=user, agent=agent) as client:
        response = client.get(f"/api/v1/conversations/{conversation.id}")

    assert response.status_code == 200
    assert response.json()["messages"] == [
        {
            "id": "human-1",
            "role": "human",
            "content": "Question",
            "timestamp": "2026-01-02T03:04:05Z",
        },
        {"id": "ai-1", "role": "ai", "content": "Answer", "timestamp": None},
    ]
    agent.aget_state.assert_awaited_once_with(
        {"configurable": {"thread_id": str(conversation.id)}}
    )


def test_user_can_send_and_continue_existing_conversation() -> None:
    user = _user()
    conversation = _conversation(user)
    session = FakeSession(scalar_results=[conversation, conversation])
    agent = FakeAgent()
    agent.ainvoke.side_effect = [
        {"messages": [HumanMessage(content="First"), AIMessage(content="Reply 1")]},
        {"messages": [HumanMessage(content="Second"), AIMessage(content="Reply 2")]},
    ]

    with _client(session, user=user, agent=agent) as client:
        first = client.post(
            f"/api/v1/conversations/{conversation.id}/messages",
            json={"message": "First"},
        )
        second = client.post(
            f"/api/v1/conversations/{conversation.id}/messages",
            json={"message": "Second"},
        )

    assert first.status_code == 200
    assert first.json()["assistant_response"]["content"] == "Reply 1"
    assert second.status_code == 200
    assert second.json()["assistant_response"]["content"] == "Reply 2"
    assert [call.kwargs["config"] for call in agent.ainvoke.await_args_list] == [
        {"configurable": {"thread_id": str(conversation.id)}},
        {"configurable": {"thread_id": str(conversation.id)}},
    ]


@pytest.mark.parametrize(
    ("method", "suffix", "payload"),
    [
        ("get", "", None),
        ("post", "/messages", {"message": "secret"}),
        ("patch", "", {"title": "Stolen"}),
        ("delete", "", None),
    ],
)
def test_user_cannot_access_another_users_conversation(
    method: str,
    suffix: str,
    payload: dict | None,
) -> None:
    owner = _user()
    other_user = _user()
    conversation = _conversation(owner)
    session = FakeSession(scalar_results=[None])
    agent = FakeAgent()

    with _client(session, user=other_user, agent=agent) as client:
        response = getattr(client, method)(
            f"/api/v1/conversations/{conversation.id}{suffix}",
            json=payload,
        ) if payload is not None else getattr(client, method)(
            f"/api/v1/conversations/{conversation.id}{suffix}"
        )

    assert response.status_code == 404
    assert response.json()["detail"] == "Conversation not found"
    assert "user_id" in str(session.statements[0])
    agent.aget_state.assert_not_awaited()
    agent.ainvoke.assert_not_awaited()


def test_deleted_conversations_are_not_returned() -> None:
    user = _user()
    active = _conversation(user)
    session = FakeSession(scalar_results=[1], scalars_results=[[active]])

    with _client(session, user=user) as client:
        response = client.get("/api/v1/conversations")

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert len(response.json()["conversations"]) == 1
    assert all("is_deleted" in str(statement) for statement in session.statements)


def test_invalid_and_empty_message_inputs_are_rejected() -> None:
    user = _user()
    session = FakeSession()
    with _client(session, user=user) as client:
        empty = client.post(
            f"/api/v1/conversations/{uuid4()}/messages",
            json={"message": "   "},
        )
        invalid_thread = client.get("/api/v1/conversations/not-a-uuid")

    assert empty.status_code == 422
    assert invalid_thread.status_code == 422


def test_existing_streaming_chat_checks_conversation_ownership() -> None:
    owner = _user()
    other_user = _user()
    conversation = _conversation(owner)
    session = FakeSession(scalar_results=[None])
    agent = FakeAgent()

    with _client(session, user=other_user, agent=agent) as client:
        response = client.post(
            "/api/v1/chat",
            json={"message": "try to use someone else's thread", "thread_id": str(conversation.id)},
        )

    assert response.status_code == 404
    assert "user_id" in str(session.statements[0])
    assert agent.streamed == []


def test_streaming_chat_endpoint_returns_rag_output(monkeypatch) -> None:
    user = _user()
    conversation = _conversation(user)
    session = FakeSession(scalar_results=[conversation])

    class FakeRagPipeline:
        async def generate(self, *, query, config):
            assert query == "Find the relevant case"
            assert config["configurable"]["thread_id"] == str(conversation.id)
            yield AIMessage(content="A streamed legal answer"), {}

    monkeypatch.setattr(
        "backend.api.routes.llm_chat.RAGFactory.create",
        lambda strategy: FakeRagPipeline(),
    )

    with _client(session, user=user) as client:
        response = client.post(
            "/api/v1/chat",
            json={
                "message": "Find the relevant case",
                "thread_id": str(conversation.id),
            },
        )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.text == "data: A streamed legal answer\n\n"


def test_user_can_rename_and_soft_delete_owned_conversation() -> None:
    user = _user()
    conversation = _conversation(user)
    session = FakeSession(scalar_results=[conversation, conversation])

    with _client(session, user=user) as client:
        renamed = client.patch(
            f"/api/v1/conversations/{conversation.id}",
            json={"title": "Updated title"},
        )
        deleted = client.delete(f"/api/v1/conversations/{conversation.id}")

    assert renamed.status_code == 200
    assert renamed.json()["title"] == "Updated title"
    assert deleted.status_code == 204
    assert conversation.is_deleted is True
    assert conversation.id is not None


def test_conversation_routes_require_authentication() -> None:
    session = FakeSession()
    with _client(session, authenticate=False) as client:
        response = client.post("/api/v1/conversations", json={})

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_checkpointer_failure_does_not_leak_internal_details() -> None:
    user = _user()
    conversation = _conversation(user)
    session = FakeSession(scalar_results=[conversation])
    agent = FakeAgent()
    agent.aget_state.side_effect = RuntimeError("database credentials leaked")

    with _client(session, user=user, agent=agent) as client:
        response = client.get(f"/api/v1/conversations/{conversation.id}")

    assert response.status_code == 503
    assert response.json()["detail"] == "Conversation history is temporarily unavailable"
    assert "credentials" not in response.text
