# Legal Agent Lifespan & Checkpointer Specification

## 1. Create Legal Agent Lifespan

- Create `agent_lifespan` in `backend/agents/legal_agent.py`.
- Initialize the PostgreSQL connection pool during FastAPI startup.
- Initialize the LangGraph Checkpointer and Store using the shared connection pool.
- Create the legal agent using `create_agent()`.
- Store the agent, checkpointer, store, and database pool in `app.state`.
- Close the database pool during application shutdown.

## 2. Add PostgreSQL Checkpointer

- Use `AsyncPostgresSaver` for persistent conversation state.
- Run `checkpointer.setup()` during application startup to ensure the required tables exist.
- Use `thread_id` to identify each conversation.
- Save conversation messages and workflow state in PostgreSQL.
- Restore previous conversation state when the same `thread_id` is used.
- Support LangGraph workflow interruptions and resuming using saved checkpoints.

## 3. Add PostgreSQL Store

- Use `AsyncPostgresStore` for long-term user memory.
- Run `store.setup()` during application startup.
- Store user memories using user-specific namespaces.
- Retrieve memories when needed across different conversations.
- Memory extraction and saving logic will be implemented separately.

## 4. Update FastAPI API Layer

- Reuse the legal agent created during application startup.
- Access the agent through `request.app.state.legal_agent`.
- Pass the appropriate `thread_id` for every conversation.
- Do not create a new agent or database pool for each API request.
- Add support for resuming interrupted workflows.

## 5. Expected Behaviour

- Multiple users can use the same initialized agent.
- Each conversation maintains independent state using its own `thread_id`.
- Conversation history persists across server restarts.
- Interrupted workflows can resume from their saved checkpoints.
- User memories can be shared across conversations through Store, when explicitly saved and retrieved.
