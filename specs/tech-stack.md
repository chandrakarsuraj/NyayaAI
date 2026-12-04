# NyayaAI Technology Stack

This document records the current working technology choices. A choice marked **To decide** is intentionally not treated as finalized.

## Application architecture

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | Streamlit | Initial user interface and chat experience |
| Backend | Python + FastAPI | API endpoints, request validation, application orchestration |
| Authentication | Supabase Auth | User sign-up, sign-in, and identity |
| Relational database | PostgreSQL (Supabase initially) | Application data, users' application metadata, document metadata |
| Vector search | pgvector | Store and retrieve document embeddings |
| AI orchestration | LangChain, then LangGraph where useful | Retrieval chains, tool use, and multi-step workflows |
| LLM | **To decide** | Answer generation and other language-model tasks |
| Embeddings | **To decide** | Convert document chunks and queries into vectors |
| Observability | **To decide** | Application traces, LLM traces, metrics, and logs |
| Deployment | AWS | Host application services and supporting infrastructure |
| Packaging | Docker | Reproducible application environments |
| Dependency management | uv | Python dependencies and lockfile management |

## Working decisions and boundaries

### Frontend
- Use Streamlit for the first version to keep the initial UI simple.
- Keep business logic and data access in the backend; the frontend should call FastAPI rather than contain core application logic.
- Revisit the frontend technology only if product requirements outgrow Streamlit.

### Backend
- Use FastAPI for HTTP APIs.
- Keep routes thin. Put business logic in services and isolate database access.
- Validate request and response schemas.
- Add authentication and authorization checks before exposing user-specific data.

### Database and authentication
- Start with Supabase for managed PostgreSQL and Supabase Auth, subject to validating the free-tier and production requirements.
- Use pgvector for embedding storage and similarity search in the initial implementation.
- Keep original PDFs in object/file storage rather than treating the relational database as the primary home for raw documents.
- Store document metadata, processing status, chunk metadata, and embeddings in PostgreSQL as appropriate.
- Enforce authorization in the backend and, where applicable, with PostgreSQL Row Level Security (RLS).
- Reassess AWS-managed PostgreSQL/Aurora when measured workload, operational needs, or deployment architecture justify the move. Do not introduce Aurora solely for a small development dataset.

### RAG and orchestration
- Implement a straightforward baseline RAG pipeline before adding advanced patterns.
- Add techniques such as hybrid retrieval, reranking, query transformation, multi-query retrieval, contextual retrieval, agentic RAG, corrective RAG, or Graph RAG only as separate experiments with measurable acceptance criteria.
- Use LangGraph when explicit state, branching, cycles, human review, or durable multi-step orchestration is genuinely needed. Do not use an agent for a workflow that a simple function or chain can handle.

### Python tooling
- Use `uv` for dependency management and environment setup.
- Commit `pyproject.toml` and `uv.lock`.
- Use `uv add` and `uv remove` to change dependencies; do not manually edit `uv.lock`.
- Use `uv sync --locked` in CI and reproducible deployment workflows.
- Do not commit `.venv`, secrets, or local environment files.

### AWS and deployment
- Use Docker to package services.
- Keep infrastructure choices small and cost-aware during development.
- Introduce infrastructure-as-code and CI/CD in a later, deliberate phase.
- Load-test the deployed system before making scaling claims or selecting larger infrastructure.

## Repository conventions

Suggested initial structure (adjust to the actual repository as it evolves):

```text
NyayaAI/
├── specs/
│   ├── mission.md
│   ├── tech-stack.md
│   └── roadmap.md
├── backend/
├── frontend/
├── data/
│   └── README.md
├── tests/
├── scripts/
├── pyproject.toml
├── uv.lock
├── .python-version
├── .env.example
├── .gitignore
└── README.md
```

Do not commit source PDFs or datasets unless their license and repository size make that appropriate. Keep secrets out of Git and provide an `.env.example` containing variable names and safe placeholders only.

## Decisions to revisit

- LLM provider and model
- Embedding model and vector dimensions
- PDF parsing/OCR strategy
- Exact Supabase versus AWS database boundary for production
- Object storage choice
- Observability platform
- Hosting topology and infrastructure-as-code tool
- Expected users, traffic, availability targets, and budget

Record significant changes here when a decision becomes final. Update this document when the actual implementation differs from the planned stack.
