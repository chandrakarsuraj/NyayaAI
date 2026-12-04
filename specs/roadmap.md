# NyayaAI Implementation Roadmap

This roadmap is intentionally divided into small phases. Complete and verify each phase before moving to the next. Avoid building advanced architecture before the baseline product works.

## Working rules

- Keep each phase small enough to implement, test, and review independently.
- Prefer a working vertical slice over large amounts of unfinished scaffolding.
- Add a test or an explicit verification step to every meaningful feature.
- Record decisions and trade-offs in `specs/`.
- Do not claim production readiness or scalability without measurements.
- Keep credentials, private legal documents, and user data out of source control.

## Phase 0 — Project foundation

1. Create the repository and confirm the default branch.
2. Add the `specs/` directory and these three constitution documents.
3. Create the initial README with project purpose and local setup.
4. Initialize Python project metadata with `uv`.
5. Add and commit `pyproject.toml`, `uv.lock`, and `.python-version`.
6. Add `.gitignore` for virtual environments, caches, local data, and secrets.
7. Add `.env.example` with placeholder variable names.
8. Confirm a clean clone can run `uv sync --locked`.

**Exit criteria:** A clean checkout has documented setup instructions and installs dependencies reproducibly.

## Phase 1 — Minimal application skeleton

1. Create the backend package.
2. Create a FastAPI application entry point.
3. Add a `/health` endpoint.
4. Add configuration loading from environment variables.
5. Add structured application logging.
6. Add a small automated test for the health endpoint.
7. Create the Streamlit frontend entry point.
8. Make the frontend call the backend health endpoint.
9. Run both applications locally and verify the end-to-end connection.

**Exit criteria:** Streamlit can reach FastAPI, configuration is externalized, and the health test passes.

## Phase 2 — Data inventory and legal-source preparation

1. Inventory the available legal PDFs and record their source and provenance.
2. Check usage rights, licensing, and whether redistribution or processing is permitted.
3. Record document title, issuing authority/court, date, document type, source URL, and other available metadata.
4. Identify scanned PDFs versus text-based PDFs.
5. Select a small representative sample for development.
6. Define a consistent document ID and metadata schema.
7. Decide how original files will be stored; do not put the full raw dataset in PostgreSQL.
8. Write a data-ingestion README describing sources and limitations.

**Exit criteria:** A small, legally usable sample is catalogued, traceable to its source, and ready for extraction.

## Phase 3 — PDF extraction baseline

1. Select a PDF extraction library and document why it was chosen.
2. Extract text from one representative PDF.
3. Preserve page numbers and document metadata.
4. Detect empty or unusually short extracted pages.
5. Add extraction error handling.
6. Save extracted output in a development-only location.
7. Add tests for a normal PDF and a problematic PDF.
8. Inspect extracted text manually for quality.

**Exit criteria:** The sample documents produce usable text with page-level provenance and detectable extraction failures.

## Phase 4 — Cleaning, chunking, and embeddings

1. Define minimal text-cleaning rules without removing legal meaning.
2. Preserve headings, section identifiers, page numbers, and document references where possible.
3. Implement a baseline recursive chunking strategy.
4. Record chunk size and overlap in configuration.
5. Attach source metadata to every chunk.
6. Select an embedding model and record its version and dimensions.
7. Generate embeddings for the sample dataset.
8. Validate vector dimensions and handle failed embedding requests.
9. Compare a small number of chunking settings on representative questions.

**Exit criteria:** Each stored chunk can be traced back to its source document and page, and its embedding can be reproduced.

## Phase 5 — PostgreSQL and vector retrieval

1. Create the development PostgreSQL project/database.
2. Enable pgvector.
3. Define tables for documents, chunks, and ingestion status.
4. Add appropriate primary keys, foreign keys, and indexes.
5. Store chunk text, metadata, and embeddings.
6. Implement a database connection layer.
7. Implement top-k similarity retrieval.
8. Add metadata filters where required.
9. Test retrieval against a small set of known questions.
10. Record retrieval latency and relevance observations.

**Exit criteria:** A query returns relevant chunks with document and page provenance.

## Phase 6 — Baseline RAG API

1. Define the question request schema.
2. Define the answer response schema, including sources.
3. Implement query embedding.
4. Retrieve relevant chunks.
5. Construct a prompt that clearly separates instructions from source context.
6. Call the selected LLM.
7. Return the answer and supporting source references.
8. Handle no-result and low-evidence cases.
9. Add timeouts and provider-error handling.
10. Write unit and integration tests using mocked model calls where appropriate.

**Exit criteria:** A user can submit a question to FastAPI and receive an answer with inspectable source references—or a clear insufficient-evidence response.

## Phase 7 — First usable chat experience

1. Build a basic Streamlit chat interface.
2. Connect it to the question API.
3. Display the answer clearly.
4. Display source titles, page numbers, and relevant excerpts.
5. Show loading and error states.
6. Preserve conversation state for the current session.
7. Add basic input validation.
8. Test the complete question-to-answer flow manually.

**Exit criteria:** A user can ask a question and inspect the answer's supporting material through the UI.

## Phase 8 — Authentication and data security

1. Configure Supabase Auth for the development environment.
2. Implement the chosen authentication flow in the frontend.
3. Pass and validate access tokens at the backend.
4. Identify which records are public and which are user-specific.
5. Define authorization rules and database ownership relationships.
6. Configure and test RLS where applicable.
7. Add tests proving users cannot access another user's private records.
8. Ensure secrets and tokens are never written to logs.
9. Document data retention and deletion expectations.

**Exit criteria:** Protected API operations authenticate users and enforce authorization; cross-user access tests pass.

## Phase 9 — Evaluation and RAG quality

1. Create a small, reviewed evaluation dataset of legal questions.
2. Record expected source documents or passages for each question.
3. Define answer-quality and retrieval-quality criteria.
4. Evaluate retrieval relevance and recall.
5. Evaluate answer faithfulness to retrieved context.
6. Check citation/source correctness.
7. Track unsupported claims and appropriate abstention.
8. Establish a baseline before changing retrieval techniques.
9. Save evaluation results so later experiments can be compared.

**Exit criteria:** There is a repeatable evaluation process and a documented baseline; quality regressions can be detected.

## Phase 10 — RAG experiments

Run these as independent experiments. Keep the baseline available for comparison.

1. Try alternative chunk sizes and overlap.
2. Compare recursive and semantic chunking.
3. Add metadata-aware retrieval.
4. Experiment with hybrid keyword and vector search.
5. Evaluate a reranker.
6. Experiment with query rewriting or multi-query retrieval.
7. Consider contextual retrieval if it addresses a measured failure.
8. Try agentic or corrective retrieval only when the baseline demonstrates a need.
9. Consider Graph RAG only if relationships across legal entities and documents justify the added complexity.
10. Compare every experiment using the same evaluation set, latency, and cost measurements.

**Exit criteria:** Each adopted technique demonstrates a measurable improvement or a clear operational benefit.

## Phase 11 — Observability and reliability

1. Standardize request IDs and correlation IDs.
2. Add structured logs for API requests and failures.
3. Trace retrieval and model-call steps.
4. Record latency, token usage, and provider errors where available.
5. Redact personal data and secrets from traces.
6. Add basic metrics and health checks.
7. Define timeout and retry policies carefully.
8. Test failure paths such as database outage and model-provider errors.
9. Document how to investigate a failed request.

**Exit criteria:** A request can be traced across the application without exposing sensitive information, and key failures are diagnosable.

## Phase 12 — Containerization and CI

1. Create a Dockerfile for the backend.
2. Build and run the backend container locally.
3. Add a Dockerfile or documented container strategy for the frontend.
4. Configure environment variables without baking secrets into images.
5. Add a local development Compose setup if it simplifies dependencies.
6. Add CI to install dependencies with `uv sync --locked`.
7. Run linting, type checks, and tests in CI.
8. Build container images in CI.
9. Document image tagging and release conventions.

**Exit criteria:** CI validates changes and the application can be built and run from containers.

## Phase 13 — AWS deployment

1. Choose the first AWS hosting topology based on the application's actual needs.
2. Estimate development and expected production costs.
3. Select compute, networking, database, and file-storage services.
4. Define secrets management and IAM permissions.
5. Configure a development environment.
6. Deploy the backend container.
7. Deploy the frontend.
8. Connect the managed database and file storage securely.
9. Configure HTTPS and domain routing if required.
10. Verify health checks, logs, authentication, and the complete user flow.
11. Document rollback and recovery steps.

**Exit criteria:** A deployed environment serves the complete application over secure connections and has documented operational steps.

## Phase 14 — Load testing and scaling

1. Define expected usage scenarios and target traffic.
2. Establish baseline latency and error-rate measurements.
3. Create realistic load tests with Locust or an equivalent tool.
4. Test gradual traffic increases.
5. Test concurrent question submissions.
6. Measure API, database, retrieval, and LLM-provider bottlenecks separately.
7. Track cost per question and resource utilization.
8. Tune connection pooling, indexes, and caching only where measurements justify it.
9. Test rate limits, backpressure, and graceful failure.
10. Repeat tests after each significant infrastructure change.
11. Document the tested capacity and its assumptions.

**Exit criteria:** Capacity, bottlenecks, failure behavior, and approximate operating costs are supported by repeatable test results—not estimates alone.

## Phase 15 — Production hardening and controlled release

1. Review authentication, authorization, and data-retention controls.
2. Review dependency vulnerabilities and update policy.
3. Verify backups and restoration procedures.
4. Add abuse protection and appropriate rate limits.
5. Review legal disclaimers, source attribution, and product limitations.
6. Add user feedback/reporting for incorrect or unsupported answers.
7. Run regression evaluations before releases.
8. Prepare incident response and support procedures.
9. Release to a small group of users.
10. Monitor quality, reliability, latency, and cost before expanding access.

**Exit criteria:** The release has documented operational safeguards, repeatable quality checks, and a controlled rollout plan.

## Roadmap change policy

The roadmap is a living plan. Reorder or split phases when implementation evidence requires it, but record why. Do not silently skip security, source provenance, evaluation, or testing work just to reach deployment faster.
