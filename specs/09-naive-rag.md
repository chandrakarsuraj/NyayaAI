Implemented a basic Retrieval-Augmented Generation (RAG) pipeline for NyayaAI to provide context-aware answers using Indian legal judgments stored in PostgreSQL with PGVector.

The pipeline retrieves relevant legal documents based on the user's query and passes the retrieved context to an LLM-powered legal agent.

2. Architecture

The Naive RAG pipeline follows this workflow:

User submits a question through the /chat API.

RAG Factory selects the configured RAG strategy.

Naive RAG retrieves relevant documents from PGVector.

Retrieved documents are formatted into context.

Context and user query are passed to the legal agent.

The agent generates and streams the response.

FastAPI returns the response using Server-Sent Events (SSE).