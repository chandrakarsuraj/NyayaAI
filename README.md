# NyayaAI

An AI-assisted legal research application focused on Indian case law. The repository currently contains a React/Vite web client, a FastAPI backend, PostgreSQL-backed application data and vector search, document-ingestion scripts, and three selectable RAG strategies.

> **Implementation status:** This README describes what is present in source, not what is deployed or production-ready. Several integration gaps are called out below. Generated answers should be independently checked against primary legal sources; the chat API currently streams answer text and does not return a structured citation payload.

## Contents

- [Project overview](#project-overview)
- [Project goals and intended scope](#project-goals-and-intended-scope)
- [Features and implementation status](#features-and-implementation-status)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Repository layout](#repository-layout)
- [Application workflow](#application-workflow)
- [Local development setup](#local-development-setup)
- [Containerization and delivery](#containerization-and-delivery)
- [Configuration and environment variables](#configuration-and-environment-variables)
- [API reference](#api-reference)
- [Data model and persistence](#data-model-and-persistence)
- [AI, RAG, and ingestion](#ai-rag-and-ingestion)
- [AWS and Terraform](#aws-and-terraform)
- [Testing and evaluation](#testing-and-evaluation)
- [Roadmap, performance, and scaling](#roadmap-performance-and-scaling)
- [Security considerations](#security-considerations)
- [Logging and monitoring](#logging-and-monitoring)
- [Known limitations and troubleshooting](#known-limitations-and-troubleshooting)
- [Contributing](#contributing)
- [License](#license)
- [Research reference](#research-reference)

## Project overview

NyayaAI brings together an authenticated legal-research workspace, conversation-based chat, PostgreSQL case/document metadata, and retrieval-augmented generation. The frontend is a React and TypeScript single-page application built with Vite. The backend is a FastAPI application with Firebase ID-token verification and LangChain/LangGraph-based RAG code.

The repository is a work in progress. In particular, the checked-in Terraform is a development configuration rather than evidence of deployed infrastructure, and the available specs include plans and statements that do not all match current runtime code. Use the implementation-status and limitations sections as the current source-grounded summary.

## Project goals and intended scope

The project instructions describe NyayaAI as a learning-oriented Indian legal research platform, with goals that include case-law research, document analysis, legal question answering, and source-grounded responses. Those goals describe the project direction, not a guarantee that every workflow is implemented in the current application. The checked-in app is centered on authenticated conversations, RAG-backed chat, and a separate batch-ingestion path; no specific user-role model or legal-advice workflow is defined by the runtime code.

## Features and implementation status

### Present in the repository

- React/TypeScript chat workspace with Firebase sign-in, conversation listing/creation, rename/delete controls, and streamed chat responses.
- FastAPI health, home, chat, and conversation routes under `/api/v1`.
- Firebase Admin verification of bearer ID tokens; conversation and chat operations resolve a database user and scope conversation access to that user.
- PostgreSQL relational models for users, conversations, Indian case metadata, and source-document metadata.
- A PGVector collection used by the RAG retrievers, plus batch PDF/metadata ingestion code.
- Three strategies selectable in the RAG factory: `naive`, `hybrid`, and `agentic`.
- A Mangum Lambda entry point and a Terraform `dev` configuration.
- Frontend SSE parser tests and standalone RAG evaluation scripts.

### Partial or not integrated end to end

- `POST /api/v1/conversations/{thread_id}/messages` is implemented as a separate path, but the application lifespan does not set `app.state.legal_agent`; without an external injection it returns `503`.
- LangGraph saver/store code is present, but the inspected paths do not call the saver’s `setup()`, and a checked-in Alembic migration drops the LangGraph checkpoint tables. Durable conversation-history behavior therefore depends on database setup and migration state and should not be assumed to work in every environment.
- Guardrails code/configuration exists, but the chat route and RAG pipelines do not apply it.
- Neo4j graph ingestion is a standalone experiment for a hard-coded PDF; it is not connected to the RAG factory or chat path.
- The API returns streamed answer text, not a structured source/citation object. Prompts may ask for grounded answers, but the current response contract does not independently validate or expose citations.
- The RAG strategy setting has no source default. Chat requires `RAG_STRATEGY` to be set to one of the three factory strategies.
- The Compose backend image/command combination is not verified as a local HTTP server: the backend image uses the AWS Lambda base image and `lambda_handler.handler`, while a separate Uvicorn entry script is not configured as its Docker entrypoint.

### Planned or not currently evidenced as working features

The `specs/` directory and project instructions describe broader goals, including additional RAG patterns, richer legal-source experiences, production deployment, and expanded testing. Those documents are not proof that the features are implemented. The active RAG factory supports only `naive`, `hybrid`, and `agentic`; no backend unit-test suite, load-test suite, or CI workflow was found. The Terraform does not define the CloudFront/API Gateway topology described in some frontend deployment guidance.

## Architecture

### Runtime request and data flow

```mermaid
flowchart LR
  U[User] --> FE[React and TypeScript app]
  FE -->|Sign in| FA[Firebase Authentication]
  FE -->|Bearer ID token: REST and SSE| API[FastAPI application]
  API -->|Verify token| FADM[Firebase Admin]
  API --> ORM[SQLAlchemy and asyncpg]
  ORM --> DB[(PostgreSQL)]
  API --> RF[RAGFactory]
  RF --> N[Naive retrieval]
  RF --> H[Hybrid retrieval]
  RF --> A[Agentic routing]
  N --> V[(PGVector: legal_judgments)]
  H --> V
  A --> V
  N --> LLM[LiteLLM model router]
  H --> LLM
  A --> LLM
  LLM -->|Streamed text| API
  API -->|text/event-stream| FE
  ING[Batch ingestion scripts] -->|Case and document metadata| DB
  ING -->|Chunks and embeddings| V
  A -.-> CP[(LangGraph Postgres checkpoint/store path)]
```

The browser obtains a Firebase ID token and sends it as a bearer token to protected API routes. `/api/v1/chat` creates the configured RAG pipeline and streams generated tokens as Server-Sent Events (SSE). The ingestion code is a separate batch workflow; it is not run by FastAPI startup or by a chat request.

### Development Terraform resources (configuration only)

```mermaid
flowchart LR
  Browser[Browser] -->|Static website| S3[S3 website bucket]
  Browser -.->|API requests| URL[Unauthenticated Lambda Function URL]
  URL --> Fn[Lambda container: FastAPI via Mangum]
  ECR[ECR repository] --> Fn
  TF[Terraform dev configuration] -. defines .-> S3
  TF -. defines .-> ECR
  TF -. defines .-> Fn
  TF -. defines .-> URL
```

This diagram describes resources declared in Terraform, not resources confirmed to exist in an AWS account. The checked-in configuration has no CloudFront or API Gateway resource. See [AWS and Terraform](#aws-and-terraform) for CORS and deployment caveats.

## Technology stack

| Area | Current implementation in source |
|---|---|
| Web client | React, TypeScript, Vite |
| Authentication | Firebase Authentication in the browser; Firebase Admin ID-token verification in FastAPI |
| API | FastAPI, Pydantic, Uvicorn for the standalone development entry point |
| Persistence | PostgreSQL, SQLAlchemy/asyncpg for application models; psycopg and LangGraph Postgres components for RAG persistence paths |
| Vector retrieval | LangChain PGVector with PostgreSQL’s `vector` extension |
| AI orchestration | LangChain, LangGraph, LangMem, and a LiteLLM router |
| Embeddings | OpenAI `text-embedding-3-small` in the inspected ingestion/retriever code |
| PDF processing | PyMuPDF and metadata-extraction scripts |
| AWS integration | Mangum Lambda handler, ECR, S3 website bucket, Lambda Function URL, Secrets Manager, and Terraform declarations |
| Frontend tests | Node’s built-in test runner and TypeScript type checking |

The repository does not establish Supabase as the current database host or authentication service. Some specs mention Supabase, and some deployment guidance describes CloudFront/API Gateway; those are not the services configured by the current application/Terraform source. Chroma and Redis-related dependencies/settings are present, but the inspected runtime paths do not use them as the application’s vector store or cache.

## Repository layout

```text
.
├── backend/                 # FastAPI routes, auth, services, DB setup, Lambda image
├── datamodel/               # SQLAlchemy models and Alembic migrations
├── frontend/                # React/TypeScript/Vite application and SSE tests
├── rag/                     # Retrieval strategies, model router, memory, evaluation
├── ingestion/               # Batch PDF/metadata and standalone graph-ingestion scripts
├── data/                    # Repository data assets
├── infra/terraform/         # Terraform dev environment
├── specs/                   # Design and roadmap documents; some are stale
├── docs/                    # Empty in the inspected checkout
├── .github/workflows/       # Empty in the inspected checkout
├── docker-compose.yml       # Frontend and backend development services
├── pyproject.toml           # Root Python project metadata
└── README.md
```

Backend, RAG, and datamodel Python dependencies are declared in their subprojects; the root Python project does not provide a unified dependency list. Infrastructure naming includes `ScoutAI`/`scoutai` in some resources even though the application is named NyayaAI.

## Application workflow

1. A user signs in through Firebase in the browser.
2. The frontend obtains a current Firebase ID token and sends it as `Authorization: Bearer …` for protected API calls.
3. The backend verifies the token. Conversation and chat routes resolve/upsert a database user from the verified Firebase UID.
4. The user creates or selects a conversation. The conversation UUID is used as the LangGraph `thread_id` in the RAG path.
5. The chat endpoint selects the strategy configured by `RAG_STRATEGY`, retrieves legal context, invokes the model router, and streams token text to the frontend as SSE.
6. Separately, the ingestion scripts parse source documents, upsert case/document metadata, chunk text, and write embeddings to PGVector.

The frontend’s local Vite configuration can proxy `/api` requests during development. A browser-hosted production frontend instead requires an API origin and matching server-side CORS policy.

## Local development setup

### Prerequisites

- Node.js with support for the repository’s `node --experimental-strip-types` test command (Node 22 or newer is a practical choice).
- Python 3.12 or newer and `uv` for the backend/RAG subprojects.
- PostgreSQL with the `vector` extension for database-backed API/RAG paths.
- Firebase project configuration and a server-side Firebase service-account credential file for protected backend routes.
- A configured model provider for the selected RAG path. Provider connectivity and credentials are not validated by these setup instructions.

Do not put credential values in this README or commit local credential files. Use local environment files and a secret manager appropriate to the deployment.

### Frontend

```bash
cd frontend
cp .env.example .env.local
# Fill the VITE_* values in .env.local with your local Firebase/API configuration.
npm ci
npm run dev
```

The Vite development server uses the frontend configuration; `VITE_DEV_API_PROXY` and `VITE_API_BASE_URL` control local API routing. The default development port is `5173`.

### Backend (standalone development entry point)

From the repository root, prepare the backend environment using its project manifest and lockfile, then start the Uvicorn application:

```bash
cd backend
uv sync --locked
uv run uvicorn main:app --host 0.0.0.0 --port 8000
```

Configure the backend and RAG environment values described below before making authenticated or model-backed requests. The backend settings load from `backend/.env`; RAG configuration also has its own settings/dotenv path under `rag/`. The API’s database session needs PostgreSQL, and the Firebase Admin SDK needs a valid project ID and service-account path.

The repository also has a Docker Compose file, but the checked-in backend Dockerfile’s Lambda handler command and the Compose port mapping do not establish a working Uvicorn service at `localhost:8000`. Verify/fix that container integration before relying on `docker compose up` as a complete local stack. No deployment was performed as part of this README update.

## Containerization and delivery

The repository contains separate frontend and backend build definitions plus a Compose file:

- [`frontend/build/Dockerfile`](frontend/build/Dockerfile) installs from the npm lockfile and starts the Vite server through [`frontend/build/entry.sh`](frontend/build/entry.sh). This is a development-oriented frontend container.
- [`backend/build/Dockerfile`](backend/build/Dockerfile) uses the AWS Lambda Python 3.12 base image, installs the backend dependencies, and starts `lambda_handler.handler`.
- [`docker-compose.yml`](docker-compose.yml) defines frontend and backend services and maps host ports `5173` and `8000`. The backend image’s configured Lambda handler is not an ordinary Uvicorn server, and the separate Uvicorn entry script is not selected by that Dockerfile. The current Compose mapping therefore does not establish a working browser-to-API local stack; use the standalone development instructions above or reconcile the container commands deliberately.

The checked-in `.github/workflows/` directory is empty, and no image-publish/deployment pipeline or Terraform deployment script was found. Container and Terraform files are configuration only, not proof that images or AWS resources have been built or deployed.

## Configuration and environment variables

The only tracked example environment file found is [`frontend/.env.example`](frontend/.env.example). Root/backend/frontend local `.env` files and production environment files may exist in a checkout; their values were not inspected and are not reproduced here. Variable names below come from the checked-in examples, application settings, model code, or Compose declarations. Presence in Compose alone does not prove a setting is consumed at runtime.

### Frontend variables

| Variable | Purpose |
|---|---|
| `VITE_API_BASE_URL` | API base URL used by the browser client. |
| `VITE_DEV_API_PROXY` | Enables/configures the Vite development API proxy. |
| `VITE_FIREBASE_API_KEY` | Firebase web-app configuration. This is client-side configuration, not a server credential; still configure Firebase restrictions appropriately. |
| `VITE_FIREBASE_AUTH_DOMAIN` | Firebase web-app auth domain. |
| `VITE_FIREBASE_PROJECT_ID` | Firebase project identifier used by the web client. |
| `VITE_FIREBASE_APP_ID` | Firebase web-app ID. |
| `VITE_FIREBASE_MESSAGING_SENDER_ID` | Firebase web-app sender ID. |

### Backend, RAG, and Compose variables

The checked-in Compose file declares the following names for the backend container: `APP_ENV`, `FIREBASE_PROJECT_ID`, `FIREBASE_SERVICE_ACCOUNT_PATH`, `DATABASE_HOST`, `DATABASE_PORT`, `DATABASE_NAME`, `DATABASE_USER`, `DATABASE_PASSWORD`, `OPENAI_API_KEY`, `LLM_MODEL`, `EMBEDDING_MODEL`, `GOOGLE_API_KEY`, `OLLAMA_API_KEY`, `LITELLM_MASTER_KEY`, `REDIS_HOST`, `REDIS_PORT`, `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`, `LANGSMITH_ENDPOINT`, `RAG_STRATEGY`, `NEO4J_URI`, `NEO4J_USERNAME`, and `NEO4J_PASSWORD`.

The RAG/model source also reads `OPENAI_API_KEY4`, `ANTHROPIC_API_KEY2`, `XAI_API_KEY`, and `OLLAMA_API_BASE`. In particular, Compose passes `OPENAI_API_KEY`, while the inspected LiteLLM router reads `OPENAI_API_KEY4`; align the local/deployment environment with the code before expecting that provider path to work. Redis-related variables are declared, but no Redis runtime use was found in the inspected application paths. Neo4j variables are for the separate graph-ingestion code, not the chat RAG factory.

Set `RAG_STRATEGY` to exactly one of `naive`, `hybrid`, or `agentic`; the backend setting has no default and the factory raises for absent or unsupported values. Do not copy real API keys, passwords, Firebase credentials, or tokens into documentation, issue trackers, or source control.

## API reference

All routes are mounted beneath `/api/v1`. FastAPI’s interactive API documentation is enabled at `/docs` on the backend origin. Unless noted, protected routes require `Authorization: Bearer <Firebase ID token>`.

| Method and path | Auth | Request | Success response |
|---|---|---|---|
| `GET /api/v1/health` | No | — | `200` JSON containing `status`, `service`, and UTC `timestamp`. |
| `GET /api/v1/home` | Firebase bearer token | — | `200` JSON containing a welcome message and verified user `uid`/`email`. |
| `POST /api/v1/conversations` | Firebase bearer token | Optional `{ "title": "…" }` (maximum 255 characters). | `201` conversation metadata: `conversation_id`, `thread_id`, `title`, `created_at`, `updated_at`. |
| `GET /api/v1/conversations?limit=20&offset=0` | Firebase bearer token | `limit` 1–100; `offset` ≥ 0. | `200` `{ conversations, total, limit, offset }`. |
| `GET /api/v1/conversations/{thread_id}` | Firebase bearer token | UUID path parameter. | `200` conversation metadata plus `messages`; missing, unowned, or deleted conversation returns `404`. |
| `POST /api/v1/chat` | Firebase bearer token and database-user resolution | `{ "message": "…", "thread_id": "<UUID>" }`; message must not be blank. | `200` `text/event-stream`, with token chunks as `data: …` events. Generation errors are emitted as an `event: error`. |
| `POST /api/v1/conversations/{thread_id}/messages` | Firebase bearer token | `{ "message": "…" }`. | Intended `200` JSON assistant response; currently returns `503` unless `app.state.legal_agent` is injected externally. |
| `PATCH /api/v1/conversations/{thread_id}` | Firebase bearer token | `{ "title": "…" }`; trimmed, nonblank, max 255 characters. | `200` updated conversation metadata. |
| `DELETE /api/v1/conversations/{thread_id}` | Firebase bearer token | UUID path parameter. | `204` and soft-delete of conversation metadata; checkpoint data is retained. |

The `/chat` endpoint’s streamed response is plain generated text, not a JSON object with source IDs/citations. The backend places token content directly in SSE `data:` lines, so chunks containing embedded newlines should be checked against the frontend parser. End-to-end streaming through the Lambda Function URL has not been verified. For browser requests, check that the deployed CORS policy permits the method and headers used by the frontend; the checked-in dev Function URL CORS configuration does not allow the conversation `PATCH` and `DELETE` methods.

## Data model and persistence

The application’s relational models are defined under [`datamodel/models/`](datamodel/models/); database migrations are under [`datamodel/alembic/`](datamodel/alembic/). PostgreSQL’s `vector` extension is enabled by a migration. The app uses SQLAlchemy/asyncpg for relational sessions. The RAG retrievers use LangChain PGVector collection `legal_judgments`.

```mermaid
erDiagram
  USERS ||--o{ CONVERSATIONS : owns
  CASES ||--o{ DOCUMENTS : contains
```

| Table/model | Important fields and relationships |
|---|---|
| `users` | UUID primary key, unique Firebase UID, nullable email, timestamps. One user can own many conversations. |
| `conversations` | UUID ID, user foreign key, nullable title, archived/deleted flags, timestamps. Deletion is soft; history/checkpoint data is not automatically removed. |
| `cases` | UUID ID, unique/indexed neutral citation, title, citation/year/court/date/judges and legal metadata, source path, timestamps. A case has many documents. |
| `documents` | UUID ID, required `case_id` foreign key with cascade delete, source filename, unique document hash, language/page count/extraction status, creation timestamp. |

Conversation message history is not stored as rows in the `conversations` table. The RAG pipelines use a LangGraph Postgres saver/store path keyed by the conversation UUID as `thread_id`. This is separate from the relational conversation metadata and has a migration/setup caveat described in [Known limitations and troubleshooting](#known-limitations-and-troubleshooting). Vector chunks are managed by the PGVector integration rather than a separately defined ORM chunk model in the inspected model file.

## AI, RAG, and ingestion

### RAG strategies

The factory in [`rag/rag_factory.py`](rag/rag_factory.py) supports three strategy names:

- **Naive:** vector-similarity retrieval (top 3 in the inspected retriever) followed by answer generation with retrieved context.
- **Hybrid:** combines vector similarity and PostgreSQL full-text search, then merges ranked results with reciprocal-rank fusion before generation.
- **Agentic:** an LLM router selects the naive or hybrid retrieval path; the pipeline also includes a memory-search tool and LangGraph/LangMem memory processing.

The query paths shown use OpenAI `text-embedding-3-small` embeddings and PGVector collection `legal_judgments`. The chat model is configured with a LiteLLM router. Source configuration declares primary alias `nyaya-chat` for `openai/gpt-6-luna` and fallbacks including an OpenAI alias, Anthropic `claude-sonnet-4-5`, xAI `grok-3`, and Ollama (default `llama3.2`). These are source configuration values only; provider credentials, model availability, and successful calls were not verified.

### Ingestion

[`ingestion/run_ingestion.py`](ingestion/run_ingestion.py) contains the batch case ingestion path: it reads year-organized JSON/PDF inputs, extracts metadata and PDF text, chunks text at approximately 1,500 characters with 200-character overlap, upserts case/document metadata, and writes embeddings in batches. The script entry point currently invokes 2025 and 2024; ingestion is not wired into FastAPI startup or exposed as an upload API. [`ingestion/graph_ingestion.py`](ingestion/graph_ingestion.py) is a separate one-PDF Neo4j graph-ingestion experiment and is not a production GraphRAG path.

### Guardrails and evaluation

NeMo Guardrails configuration/service code exists under [`rag/guardrails/`](rag/guardrails/), but it is not connected to the chat request path. Script-based DeepEval evaluation code and a golden dataset exist under [`rag/evaluation/`](rag/evaluation/); they are not wired as a CI quality gate. These assets should not be described as active production enforcement or automated release checks.

## AWS and Terraform

Terraform configuration is under [`infra/terraform/environments/dev/`](infra/terraform/environments/dev/). The inspected `dev` HCL declares an S3 static website bucket, ECR repository, Lambda container function, public Lambda Function URL, Secrets Manager secret, and security-group resources. This is configuration only; no deployment was performed or verified.

Important differences from some deployment guidance in the repository:

- No CloudFront or API Gateway resource is defined by the inspected Terraform.
- The S3 website bucket has a public object-read policy. Treat that as an explicit public-hosting posture and review the bucket policy before putting non-public content in the bucket.
- The Function URL has `authorization_type = "NONE"`; application Firebase verification protects authenticated routes, but the URL itself is publicly invokable. The health route is intentionally unauthenticated.
- The dev Function URL CORS policy allows the configured static-website origin, `GET`/`POST`, and `content-type`/`authorization` headers. It does not permit the `PATCH`/`DELETE` methods used for conversation rename/delete.
- The Lambda configuration does not show VPC attachment, despite subnet/security-group variables/resources in the Terraform.
- A Lambda handler is available at [`backend/lambda_handler.py`](backend/lambda_handler.py). The container uses the Lambda Python 3.12 base image.
- Terraform state, backup state, and `terraform.tfvars` are tracked in the repository. Their contents were not inspected for this README; review them for sensitive data before sharing or publishing the repository.

No repository-verified deployment command or deployment script was found. Review the Terraform and AWS security posture before planning any deployment; this README update did not deploy or change infrastructure.

## Testing and evaluation

The discovered conventional tests are the three SSE parser/error tests in [`frontend/tests/sse.test.ts`](frontend/tests/sse.test.ts). Frontend checks are:

```bash
cd frontend
npm run typecheck
npm run test:sse
npm run build
```

RAG evaluation scripts and data are in [`rag/evaluation/`](rag/evaluation/), including DeepEval-based metrics. They require the relevant application/provider/database configuration and are separate from the frontend test commands. No backend unit/integration test suite, load-test suite, or GitHub Actions workflow was found in the inspected checkout; `.github/workflows/` is empty. Evaluation scripts are not a substitute for API, migration, auth, or end-to-end tests.

## Roadmap, performance, and scaling

The repository has no current load-test suite, API performance benchmark, queue-backed ingestion worker, or verified Redis cache path. The `REDIS_*` names in Compose are not evidence of caching being active. No horizontal-scaling or production-capacity target is established by the checked-in configuration.

The design specs and project instructions describe broader future work, including additional RAG architectures, richer legal-source experiences, expanded test coverage, production delivery topology, and operational readiness. Before treating any item as committed roadmap scope, reconcile the relevant spec with the active implementation and define acceptance criteria. At present, the code-supported strategies are the three listed in [AI, RAG, and ingestion](#ai-rag-and-ingestion); broader plans are not implemented merely because they appear in `specs/`.

## Security considerations

- Never commit `.env` files, Firebase service-account JSON, API keys, database credentials, tokens, or Terraform state containing secrets. No secret values are included in this README.
- Firebase Admin verifies ID tokens (including revoked-token checking); protected conversations are scoped by the authenticated database user. Do not treat the public Lambda Function URL as an authentication boundary.
- The Function URL is publicly invokable and its current CORS methods are narrower than the API’s route methods. CORS is not an authorization mechanism; retain application-level token checks and align CORS with the intended browser methods/origins.
- Conversation deletion is soft-delete only; associated LangGraph checkpoint data is retained unless a separate cleanup process removes it.
- Terraform state/backup/tfvars files are tracked. Review the repository history and rotate credentials if any sensitive values have ever been committed; do not copy such values into documentation.
- Configure Firebase web-app restrictions and provider-side API restrictions for the exposed browser configuration. Keep server-side provider credentials outside the frontend bundle.

## Logging and monitoring

The repository has basic application logging and environment names for LangSmith, but no checked-in CI workflow, monitoring dashboard, alert policy, or verified tracing deployment was found. Environment variables such as `LANGSMITH_TRACING` and `LANGSMITH_*` being declared does not by itself prove tracing is active. For a deployed Lambda, configure and verify CloudWatch log retention/permissions and operational alarms separately; no such operational readiness is asserted here.

## Known limitations and troubleshooting

| Symptom | Likely cause / check |
|---|---|
| Chat fails before streaming starts | Set `RAG_STRATEGY` to `naive`, `hybrid`, or `agentic`; the setting has no default and unsupported values raise an error. |
| OpenAI model initialization fails | Compare environment names: Compose passes `OPENAI_API_KEY`, while the inspected LiteLLM router reads `OPENAI_API_KEY4`. Also verify that the configured model is available to the selected provider. |
| Conversation message endpoint returns `503` | The route requires `app.state.legal_agent`, which the FastAPI lifespan does not initialize in the inspected source. Use the `/api/v1/chat` path or wire the missing agent deliberately. |
| Existing conversation loads no messages or checkpoint writes fail | Check that LangGraph Postgres tables exist and are initialized. The inspected pipeline does not call saver `.setup()`, and an Alembic migration drops the checkpoint tables. Confirm migration state before relying on durable history. |
| Browser cannot rename/delete a conversation in the Terraform dev setup | The Function URL CORS policy allows `GET`/`POST`, not `PATCH`/`DELETE`; update and verify CORS at the API boundary before using those browser actions. |
| Browser API calls fail only after deployment | Check `VITE_API_BASE_URL`, the deployed API origin, allowed CORS origins/methods/headers, and Firebase token verification. The Vite dev proxy only applies during frontend development. |
| Local Compose backend does not answer on port 8000 | The Dockerfile command is the Lambda handler, while Compose maps port 8000 and the separate Uvicorn entry script is not selected as the container entrypoint. Run Uvicorn directly for local development or deliberately reconcile the container configuration. |
| Retrieval returns no legal context | Confirm PostgreSQL/pgvector availability, ingestion completion, the `legal_judgments` collection, and the required embedding provider configuration. |
| Deleted conversation data remains in the database | The API soft-deletes conversation metadata and retains LangGraph checkpoint rows; there is no cleanup workflow shown. |

The repository contains design specs and an older project instruction set that do not fully match current source (for example, Supabase/Streamlit references versus Firebase/React, and proposed CloudFront/API Gateway topology versus current Terraform). Prefer runtime code and Terraform for current implementation facts, and treat specs as design history until reconciled.

## Contributing

No `CONTRIBUTING` guide was found. Before proposing a change:

1. Check the relevant subproject manifest and its local instructions; the root Python manifest is not the sole dependency source.
2. Keep changes scoped to the component being changed and preserve the frontend/API contract unless the change explicitly updates both.
3. Run the frontend typecheck, SSE tests, and production build for frontend changes.
4. Add backend/RAG tests when changing API, database, ingestion, auth, or model behavior; those suites are not currently present in the checkout.
5. Never commit credential files, environment values, tokens, or sensitive Terraform state.

## License

No license file was found in the inspected repository. Until the project owner adds a license, reuse and redistribution terms are unspecified; do not assume the source is open for reuse.

## Research reference

The previous root README referenced [arXiv:2605.10155](https://arxiv.org/abs/2605.10155). The repository does not explain the paper’s relationship to the current implementation.
