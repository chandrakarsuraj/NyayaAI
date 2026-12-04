# CLAUDE.md — Nyay AI

> Project-wide engineering instructions for Claude Code.

## 1. Project Overview

Nyay AI is an AI-powered Indian Legal Research Platform built using advanced Retrieval-Augmented Generation (RAG), multi-agent AI systems, and Large Language Models.

The objective is to build a production-grade application that supports legal research, document analysis, case law retrieval, legal question answering, and source-grounded responses.

This is also a learning-oriented engineering project. Every feature should be implemented with an understanding of its architecture, trade-offs, and production implications.

**Important:** Read `README.md` before starting any major development task. It contains the complete project vision, technology stack, feature roadmap, and definition of done.

## 2. Technology Stack

Use the following technologies unless a documented architectural decision changes them.

| Component | Technology |
|---|---|
| Frontend | Streamlit |
| Backend | FastAPI |
| Language | Python 3.12+ |
| AI Framework | LangChain |
| Agent Orchestration | LangGraph |
| LLM Providers | OpenAI / AWS Bedrock |
| Database | Supabase PostgreSQL |
| Vector Search | pgvector |
| Authentication | Supabase Auth |
| File Storage | Supabase Storage / AWS S3 |
| Observability | Pydantic Logfire |
| RAG Evaluation | Ragas |
| AI Evaluation | DeepEval |
| Testing | Pytest |
| Load Testing | Locust |
| Containerization | Docker |
| Infrastructure as Code | Terraform |
| CI/CD | GitHub Actions |
| Cloud | AWS ECS / Fargate |
| Caching | Redis |

Do not introduce alternative technologies without explaining the reason and trade-offs.

## 3. Architecture Principles

Follow these principles throughout development.

1. Maintain strict separation between frontend and backend.
2. Streamlit must communicate with FastAPI through REST APIs.
3. All business logic must reside in the backend.
4. Keep API routes, schemas, services, repositories, and AI workflows separate.
5. Follow separation of concerns and dependency injection.
6. Keep RAG implementations modular and independently testable.
7. Avoid tightly coupling different RAG architectures.
8. Keep LLM provider integrations configurable.
9. Keep database operations inside repository/data-access layers.
10. Design services to support independent scaling.
11. Prefer simple, maintainable solutions over unnecessary abstractions.
12. Do not introduce microservices prematurely.

## 4. Code Organization

Use a modular backend architecture.

Suggested structure:

```text
nyay-ai/
│
├── CLAUDE.md
├── README.md
│
├── backend/
│   ├── main.py
│   ├── api/
│   │   ├── routes/
│   │   └── dependencies.py
│   ├── schemas/
│   ├── services/
│   ├── repositories/
│   ├── agents/
│   ├── rag/
│   ├── ingestion/
│   ├── evaluation/
│   ├── guardrails/
│   ├── observability/
│   ├── database/
│   ├── core/
│   └── utils/
│
├── frontend/
│   └── app.py
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── e2e/
│   └── evaluation/
│
├── docs/
├── specs/
├── terraform/
├── scripts/
├── docker-compose.yml
└── pyproject.toml
```

This is the target architecture, not a requirement to create every directory immediately. Introduce modules when they are needed.

## 5. Python Coding Standards

- Use Python 3.12+.
- Use type hints wherever possible.
- Use Pydantic models for request and response validation.
- Use async/await for appropriate I/O-bound operations.
- Follow clean code principles.
- Keep functions small and focused.
- Avoid unnecessary global state.
- Use dependency injection.
- Handle exceptions explicitly.
- Avoid duplicated business logic.
- Use meaningful variable and function names.
- Add docstrings for complex functions and public interfaces.
- Use configuration files and environment variables for application settings.
- Avoid hardcoded credentials, URLs, and environment-specific values.

Do not use synchronous operations inside async workflows when they can block the event loop. Use appropriate asynchronous clients or thread offloading where necessary.

## 6. RAG Engineering Guidelines

RAG is a central part of Nyay AI.

Implement each RAG architecture as an independent, reusable module.

### Architectures to support

- Naive RAG
- Advanced RAG
- Hybrid RAG
- Multi-Query RAG
- Parent-Child RAG
- Contextual RAG
- Self-Query RAG
- Hierarchical RAG
- Sentence Window RAG
- Fusion RAG
- Agentic RAG
- Corrective RAG (CRAG)
- Self-RAG
- Adaptive RAG
- Iterative RAG
- Multi-hop RAG
- GraphRAG
- Multimodal RAG

### RAG implementation rules

1. Separate ingestion, chunking, embedding, retrieval, reranking, and generation