# Conversation History API

Base path: `/api/v1`. All conversation endpoints require a valid Firebase ID token:

```http
Authorization: Bearer <firebase-id-token>
```

The authenticated Firebase UID is mapped to the application `users` table by the backend. Clients must not send an authorization `user_id`. In this API the conversation UUID is also the LangGraph `thread_id` (the current datamodel convention), so `conversation_id` and `thread_id` have the same value.

## Create a conversation

`POST /conversations`

Request body (optional):

```json
{"title": "Contract review"}
```

Response (`201 Created`):

```json
{
  "conversation_id": "4df58c5e-50c7-4c6f-b825-4960314ca875",
  "thread_id": "4df58c5e-50c7-4c6f-b825-4960314ca875",
  "title": "Contract review",
  "created_at": "2026-12-07T12:00:00Z",
  "updated_at": "2026-12-07T12:00:00Z"
}
```

If the title is omitted or blank, the stored title is `New Chat`; after the first successful message, that default title is replaced by the first message (truncated to the model's 255-character limit). Explicit titles are preserved.

## List conversations

`GET /conversations?limit=20&offset=0`

Only the caller's non-deleted conversations are returned. Results are ordered by `updated_at` descending; this endpoint does not read LangGraph checkpoints. `limit` is 1–100; `offset` is zero or greater.

Response (`200 OK`):

```json
{
  "conversations": [
    {
      "conversation_id": "4df58c5e-50c7-4c6f-b825-4960314ca875",
      "thread_id": "4df58c5e-50c7-4c6f-b825-4960314ca875",
      "title": "Contract review",
      "created_at": "2026-12-07T12:00:00Z",
      "updated_at": "2026-12-07T12:05:00Z"
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0
}
```

## Get conversation history

`GET /conversations/{thread_id}`

Response (`200 OK`):

```json
{
  "conversation_id": "4df58c5e-50c7-4c6f-b825-4960314ca875",
  "thread_id": "4df58c5e-50c7-4c6f-b825-4960314ca875",
  "title": "Contract review",
  "created_at": "2026-12-07T12:00:00Z",
  "updated_at": "2026-12-07T12:05:00Z",
  "messages": [
    {"id": "msg-1", "role": "human", "content": "Review this clause", "timestamp": null},
    {"id": "msg-2", "role": "ai", "content": "Here is the analysis…", "timestamp": null}
  ]
}
```

Messages are read from the latest LangGraph checkpoint state and returned in state order. Only human and AI messages are exposed. Available message IDs, content, and timestamps are preserved; unavailable timestamps are `null`. Tool messages and checkpoint execution metadata are not returned. An owned conversation without a checkpoint returns an empty `messages` list.

## Send a message to an existing conversation

`POST /conversations/{thread_id}/messages`

Request:

```json
{"message": "What risks should I consider?"}
```

Response (`200 OK`):

```json
{
  "conversation_id": "4df58c5e-50c7-4c6f-b825-4960314ca875",
  "thread_id": "4df58c5e-50c7-4c6f-b825-4960314ca875",
  "assistant_response": {
    "id": "msg-3",
    "role": "ai",
    "content": "Consider the following risks…",
    "timestamp": null
  }
}
```

The backend invokes the existing lifespan-managed agent with the existing thread ID; LangGraph's checkpointer persists the state. Empty or whitespace-only messages are rejected with `422`.

## Rename a conversation

`PATCH /conversations/{thread_id}`

Request:

```json
{"title": "Employment agreement review"}
```

Response (`200 OK`) is the conversation metadata object shown by the create endpoint, with the updated title and `updated_at`.

## Soft-delete a conversation

`DELETE /conversations/{thread_id}`

Response: `204 No Content`.

The row is soft-deleted and excluded from listing and all further conversation operations. **Checkpoint rows are retained**; this API does not delete or alter LangGraph tables. A future retention-aware cleanup process must be designed and separately authorized before checkpoint data is purged. Until then, checkpoint retention follows the PostgreSQL/LangGraph database's existing retention and backup policies.

## Error behavior

- `401`: missing, invalid, or expired Firebase token.
- `404`: the conversation does not exist, is soft-deleted, or is not owned by the authenticated user. The response does not disclose which case applies.
- `422`: invalid UUID, invalid pagination, empty message, or invalid title.
- `502`: the agent could not process a message.
- `503`: database or checkpointer service unavailable.
