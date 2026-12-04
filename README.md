# NyayaAI-

https://arxiv.org/abs/2605.10155?utm_source=chatgpt.com


# ⚖️ Nyay AI — AI-Powered Legal Research Platform

> **Making Indian Legal Knowledge Accessible Through AI**

Nyay AI is an AI-powered legal research and assistance platform designed to help users understand Indian laws, explore judicial judgments, research legal precedents, and retrieve relevant legal information using advanced Retrieval-Augmented Generation (RAG), multi-agent AI systems, and Large Language Models (LLMs).

The project aims to go beyond a traditional PDF-based chatbot. We will build a comprehensive legal intelligence platform implementing multiple RAG architectures, agentic workflows, evaluation frameworks, AI guardrails, governance, observability, and production-grade infrastructure.

The platform will be developed, tested, deployed, load-tested, and optimized for scalability.

---

# 1. Project Vision

Build a production-grade Indian Legal AI platform that can:

- Answer questions about Indian laws and legal provisions.
- Search and retrieve relevant Supreme Court and High Court judgments.
- Explain complex legal concepts in simple language.
- Identify relevant legal precedents.
- Compare judgments and legal provisions.
- Summarize lengthy legal documents.
- Provide source-grounded answers with citations.
- Analyze uploaded legal documents.
- Perform multi-step legal research using AI agents.

**Core principle:** Every legal response should be grounded in reliable legal sources, provide traceable citations, and clearly communicate uncertainty.

Nyay AI is intended as a legal research and information assistant, not a replacement for qualified legal professionals.

# 2. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit |
| Backend | Python, FastAPI |
| AI Framework | LangChain |
| Multi-Agent Orchestration | LangGraph |
| LLM | OpenAI / AWS Bedrock (configurable) |
| Embeddings | Configurable embedding models |
| Primary Database | Supabase PostgreSQL |
| Vector Database | Supabase pgvector |
| Authentication | Supabase Auth |
| File Storage | Supabase Storage / AWS S3 |
| Observability | Pydantic Logfire |
| LLM Tracing | OpenTelemetry + Logfire |
| RAG Evaluation | Deepeval |
| Additional Evaluation | DeepEval |
| Testing | Pytest |
| API Testing | FastAPI TestClient / HTTPX |
| Load Testing | Locust |
| Containerization | Docker |
| Infrastructure as Code | Terraform (HCL) |
| CI/CD | GitHub Actions |
| Cloud Infrastructure | AWS |
| Deployment | AWS ECS / Fargate |
| Container Registry | Amazon ECR |
| Caching | Redis |
| Monitoring | Logfire + AWS CloudWatch |

The architecture will use modular components so that individual technologies can be replaced without rewriting the entire application.

# 3. RAG Architectures We Will Implement

One of the primary objectives is to understand, implement, evaluate, and compare different RAG architectures.

We will not simply use one retrieval pipeline. Each architecture will be implemented as an independent, reusable module.

## 3.1 Foundational RAG

- [ ] Naive RAG
- [ ] Document ingestion pipelines
- [ ] PDF parsing and extraction
- [ ] Document cleaning and normalization
- [ ] Text chunking
- [ ] Recursive character splitting
- [ ] Semantic chunking
- [ ] Embedding generation
- [ ] Vector indexing
- [ ] Similarity search
- [ ] Context construction
- [ ] Retrieval and generation

## 3.2 Advanced RAG

- [ ] Query transformation
- [ ] Query rewriting
- [ ] Query expansion
- [ ] Multi-query retrieval
- [ ] Hypothetical Document Embeddings (HyDE)
- [ ] Metadata filtering
- [ ] Contextual compression
- [ ] Reranking
- [ ] Retrieval optimization
- [ ] Parent-child retrieval

## 3.3 Specialized RAG Architectures

- [ ] Hybrid RAG — vector search + BM25 keyword search
- [ ] Contextual RAG — adding contextual information to chunks
- [ ] Parent-Child RAG — retrieving smaller chunks with parent context
- [ ] Multi-Query RAG — generating multiple search queries
- [ ] Self-Query RAG — translating natural language into metadata filters
- [ ] Hierarchical RAG — retrieving information across document hierarchies
- [ ] Sentence Window RAG
- [ ] Fusion RAG — combining results from multiple retrieval strategies

## 3.4 Agentic and Self-Correcting RAG

- [ ] Agentic RAG
- [ ] Corrective RAG (CRAG)
- [ ] Self-RAG
- [ ] Adaptive RAG
- [ ] Iterative RAG
- [ ] Multi-hop RAG
- [ ] GraphRAG
- [ ] Multimodal RAG

For each architecture, we will document:

1. Problem it solves.
2. Architecture and workflow.
3. Implementation.
4. Advantages and limitations.
5. Retrieval quality.
6. Latency.
7. Token consumption and cost.
8. Comparison with other approaches.

# 4. Multi-Agent AI Architecture

We will use LangGraph to build a multi-agent legal research system.

Agents will have independent responsibilities and communicate through controlled workflows.

## Proposed Agents

### 1. Query Understanding Agent
- Understand the user's legal question.
- Identify the legal domain.
- Extract entities, dates, jurisdictions, and relevant context.
- Determine the appropriate research strategy.

### 2. Legal Research Agent
- Search relevant legal documents.
- Retrieve statutes, sections, and judgments.
- Identify relevant legal provisions.

### 3. Case Law Research Agent
- Find relevant judicial judgments.
- Identify similar cases.
- Retrieve supporting precedents.

### 4. Legal Analysis Agent
- Analyze retrieved legal information.
- Compare different legal interpretations.
- Identify relevant arguments and counterarguments.

### 5. Document Analysis Agent
- Analyze uploaded legal documents.
- Summarize lengthy documents.
- Extract relevant clauses and information.

### 6. Citation Verification Agent
- Verify whether citations exist in retrieved source material.
- Check whether generated statements are supported by evidence.
- Flag unsupported or potentially incorrect citations.

### 7. Response Generation Agent
- Combine findings from different agents.
- Generate structured responses.
- Include relevant citations and references.
- Communicate limitations and uncertainty.

## LangGraph Concepts We Will Learn

- [ ] StateGraph
- [ ] Nodes and edges
- [ ] Conditional edges
- [ ] State management
- [ ] Reducers
- [ ] Parallel execution
- [ ] Send API and map-reduce workflows
- [ ] Checkpointing and persistence
- [ ] Human-in-the-loop (HITL)
- [ ] Interrupts and resumable workflows
- [ ] Tool calling
- [ ] Subgraphs
- [ ] Multi-agent orchestration
- [ ] Error handling and retries
- [ ] Long-running workflows

We will implement both simple agent workflows and more sophisticated multi-agent research workflows.

# 5. Document Ingestion Pipeline

The ingestion system will process legal documents and make them searchable.

Supported document types:

- PDF judgments
- Indian Constitution
- Central and state legislation
- Legal notifications
- Government publications
- Scanned legal documents
- Tables and structured documents

## Ingestion Workflow

1. Upload documents.
2. Validate document format and size.
3. Store original files.
4. Extract text and metadata.
5. Perform OCR when required.
6. Clean and normalize extracted content.
7. Identify document structure.
8. Perform document-aware chunking.
9. Generate embeddings.
10. Store embeddings in pgvector.
11. Store metadata and document references.
12. Make documents available for retrieval.

We will also implement:

- [ ] Incremental ingestion
- [ ] Duplicate detection
- [ ] Document versioning
- [ ] Background ingestion workers
- [ ] Failed-job handling
- [ ] Reprocessing pipelines
- [ ] Document deletion and index synchronization

# 6. Evaluation Framework

A production RAG application cannot be evaluated only by checking whether the generated answer looks correct.

We will build an evaluation framework to measure retrieval quality, answer quality, faithfulness, and system performance.

## RAG Evaluation Using Ragas

- [ ] Faithfulness
- [ ] Answer relevancy
- [ ] Context precision
- [ ] Context recall
- [ ] Context relevancy
- [ ] Answer correctness

## Additional Evaluation Using DeepEval

- [ ] Hallucination detection
- [ ] Answer relevancy
- [ ] Faithfulness
- [ ] Contextual relevancy
- [ ] Custom evaluation metrics
- [ ] LLM-as-a-judge evaluation

## Retrieval Evaluation

- [ ] Precision@K
- [ ] Recall@K
- [ ] Mean Reciprocal Rank (MRR)
- [ ] Normalized Discounted Cumulative Gain (NDCG)
- [ ] Retrieval latency

## Agent Evaluation

- [ ] Tool selection accuracy
- [ ] Tool execution success
- [ ] Agent routing accuracy
- [ ] Task completion rate
- [ ] Multi-agent workflow correctness
- [ ] Citation verification accuracy

We will maintain a curated legal question-and-answer evaluation dataset and run evaluations whenever retrieval strategies, prompts, models, or agent workflows change.

# 7. AI Guardrails and Governance

Legal AI requires stronger safeguards than a conventional question-answering application.

We will implement guardrails at ingestion, retrieval, agent execution, and response-generation stages.

## Input Guardrails

- [ ] Prompt injection detection
- [ ] Malicious instruction detection
- [ ] Input validation
- [ ] PII detection
- [ ] Query classification
- [ ] Out-of-domain question detection

## Retrieval Guardrails

- [ ] Source validation
- [ ] Document access control
- [ ] Retrieval relevance thresholds
- [ ] Trusted-source prioritization
- [ ] Unauthorized document prevention

## Output Guardrails

- [ ] Hallucination checks
- [ ] Citation validation
- [ ] Unsupported claims detection
- [ ] Legal disclaimer generation
- [ ] Uncertainty communication
- [ ] Refusal for unsupported legal conclusions

## AI Governance

- [ ] Model version tracking
- [ ] Prompt versioning
- [ ] Dataset versioning
- [ ] Evaluation history
- [ ] Audit trails
- [ ] Agent execution logs
- [ ] Access control
- [ ] Data retention policies
- [ ] Sensitive data protection
- [ ] Human review for high-risk outputs

# 8. Observability and Monitoring

We will use Pydantic Logfire as the primary observability platform.

## Logfire Integration

- [ ] FastAPI instrumentation
- [ ] HTTP request tracing
- [ ] LangChain tracing
- [ ] LangGraph tracing
- [ ] LLM execution tracing
- [ ] Retrieval latency tracking
- [ ] Database query monitoring
- [ ] Exception tracking
- [ ] Token usage tracking
- [ ] Agent execution tracing
- [ ] End-to-end request correlation

We will also implement custom spans for important business operations.

Example trace:

Streamlit Request → FastAPI → Query Understanding → Retrieval → Reranking → LLM → Citation Verification → Final Response.

We will monitor:

- API response time
- RAG execution time
- LLM latency
- Token consumption
- Error rate
- Retrieval performance
- Database performance
- Agent execution failures

Sensitive legal documents, personal information, and confidential prompts must not be unnecessarily captured in telemetry.

# 9. Authentication and Database

Supabase will provide the primary database and authentication infrastructure.

## Supabase Authentication

- [ ] User registration
- [ ] Login and logout
- [ ] Session management
- [ ] JWT verification in FastAPI
- [ ] Role-based access control
- [ ] Protected API endpoints
- [ ] User profile management

## PostgreSQL

We will use Supabase PostgreSQL for:

- User information
- Document metadata
- Chat history
- Conversation management
- RAG configuration
- Agent execution metadata
- Evaluation results
- Audit records

## pgvector

We will use pgvector for:

- Embedding storage
- Similarity search
- Metadata filtering
- Hybrid retrieval integration
- Vector indexing
- Retrieval optimization

## Row-Level Security (RLS)

We will implement database-level access control to ensure users can access only the documents and conversations they are authorized to access.

# 10. Frontend — Streamlit

Streamlit will provide the initial user interface.

## Features

- [ ] User registration and login
- [ ] Legal AI chatbot
- [ ] Document upload
- [ ] Chat history
- [ ] Multiple RAG architecture selection
- [ ] Legal document search
- [ ] Source citations
- [ ] Retrieved document preview
- [ ] Agent execution status
- [ ] Streaming responses
- [ ] Feedback collection
- [ ] Evaluation dashboard

The frontend will communicate with FastAPI through HTTP APIs.

All AI business logic will remain in the backend so that the frontend can be replaced later without rewriting the RAG or agent systems.

# 11. Backend — FastAPI

The backend will follow a modular architecture with separation of concerns.

Responsibilities:

- Authentication and authorization
- API request validation
- Document management
- Ingestion orchestration
- RAG pipeline execution
- Multi-agent orchestration
- LLM integrations
- Database operations
- Evaluation endpoints
- Guardrail execution
- Observability
- Error handling

We will also implement:

- [ ] Pydantic request and response schemas
- [ ] Dependency injection
- [ ] Middleware
- [ ] API versioning
- [ ] Rate limiting
- [ ] Async endpoints
- [ ] Background workers
- [ ] Caching
- [ ] Pagination
- [ ] Centralized exception handling

# 12. Testing Strategy

We will test the complete application at multiple levels.

## Unit Testing

- [ ] Document processing
- [ ] Chunking
- [ ] Embedding generation
- [ ] Retrieval functions
- [ ] RAG pipelines
- [ ] Agent nodes
- [ ] Utility functions

## Integration Testing

- [ ] FastAPI endpoints
- [ ] Supabase integration
- [ ] pgvector retrieval
- [ ] Authentication
- [ ] LLM integration
- [ ] LangGraph workflows
- [ ] Document ingestion

## AI Testing

- [ ] RAG evaluation datasets
- [ ] Hallucination testing
- [ ] Citation verification
- [ ] Prompt injection testing
- [ ] Retrieval regression testing
- [ ] Agent workflow evaluation

## End-to-End Testing

- [ ] User registration
- [ ] Login
- [ ] Document upload
- [ ] Document ingestion
- [ ] Legal question submission
- [ ] RAG execution
- [ ] Citation display
- [ ] Conversation history

Testing tools: Pytest, HTTPX, and Ragas/DeepEval.

# 13. Containerization and Infrastructure

We will containerize the application and learn production infrastructure step by step.

## Docker

- [ ] Docker fundamentals
- [ ] Dockerfile
- [ ] Multi-stage builds
- [ ] Docker Compose
- [ ] Environment configuration
- [ ] Container networking
- [ ] Container health checks
- [ ] Persistent storage
- [ ] Image optimization
- [ ] Container security

## Infrastructure as Code

We will use Terraform to provision infrastructure.

Concepts:

- [ ] HCL
- [ ] Providers
- [ ] Resources
- [ ] Variables and outputs
- [ ] Data sources
- [ ] Modules
- [ ] Remote state
- [ ] State locking
- [ ] Workspaces
- [ ] IAM and security policies

# 14. AWS Deployment Architecture

We will deploy Nyay AI on AWS using production-oriented infrastructure.

## Initial Deployment

- [ ] AWS account and IAM setup
- [ ] VPC configuration
- [ ] Subnets
- [ ] Security groups
- [ ] Amazon ECR
- [ ] ECS Fargate
- [ ] Application Load Balancer
- [ ] HTTPS using ACM
- [ ] Route 53 and domain configuration
- [ ] CloudWatch integration
- [ ] Secrets Manager
- [ ] S3 document storage

Supabase will initially remain our managed database and authentication provider.

## CI/CD

We will implement CI/CD using GitHub Actions.

Pipeline:

1. Developer pushes code.
2. GitHub Actions runs linting and tests.
3. Build Docker images.
4. Scan images for vulnerabilities.
5. Push images to Amazon ECR.
6. Deploy new application versions to ECS.
7. Run health checks.
8. Verify deployment.
9. Roll back if deployment fails.

Terraform will manage infrastructure provisioning independently of application deployment.

# 15. Load Testing and Performance Engineering

We will not stop after deploying the application. We will test how it behaves under real traffic.

We will use Locust for load testing.

## Load Testing Scenarios

- [ ] 10 concurrent users
- [ ] 50 concurrent users
- [ ] 100 concurrent users
- [ ] 500 concurrent users
- [ ] 1,000 concurrent users
- [ ] Higher-load tests as infrastructure capacity permits

These are test targets, not guaranteed simultaneous-user capacity.

## Performance Metrics

- Requests per second
- Average response time
- P50 latency
- P95 latency
- P99 latency
- Error rate
- CPU utilization
- Memory utilization
- Database connection usage
- LLM response latency
- Token consumption
- Cost per request

## Performance Optimization

- [ ] Database indexing
- [ ] Connection pooling
- [ ] Async processing
- [ ] Redis caching
- [ ] Embedding caching
- [ ] Retrieval optimization
- [ ] Batch processing
- [ ] Background jobs
- [ ] LLM request optimization
- [ ] Rate limiting
- [ ] Retry and timeout policies

LLM-dependent load tests will also account for provider rate limits, concurrency quotas, and token budgets.

# 16. Scaling Architecture

We will gradually evolve the infrastructure based on measured bottlenecks.

## Phase 1 — Initial Production

- Streamlit frontend
- FastAPI backend
- Supabase database and authentication
- pgvector
- Single ECS service deployment
- Logfire observability

## Phase 2 — Horizontal Scaling

- Multiple FastAPI instances
- ECS service auto-scaling
- Application Load Balancer
- Redis caching
- Database connection pooling
- Background workers

## Phase 3 — Advanced Scaling

- Independent ingestion workers
- Separate AI inference and orchestration services
- Queue-based asynchronous processing
- Independent RAG pipeline scaling
- Database query optimization
- Distributed tracing
- Advanced cost optimization

Scaling decisions will be driven by load-test results, not assumed user counts.

# 17. Security and Production Readiness

- [ ] Secure secret management
- [ ] JWT validation
- [ ] Supabase RLS
- [ ] HTTPS
- [ ] CORS configuration
- [ ] Rate limiting
- [ ] Input validation
- [ ] SQL injection prevention
- [ ] Prompt injection defense
- [ ] File upload validation
- [ ] Dependency vulnerability scanning
- [ ] Audit logging
- [ ] Backup and recovery
- [ ] Data retention policies
- [ ] Least-privilege IAM policies

# 18. Development Roadmap

We will implement the project in incremental milestones.

| Phase | Deliverable |
|---|---|
| 1 | Project setup and architecture |
| 2 | Supabase authentication and database |
| 3 | Document ingestion pipeline |
| 4 | Naive RAG implementation |
| 5 | Advanced and hybrid RAG |
| 6 | Specialized RAG architectures |
| 7 | GraphRAG and multimodal RAG |
| 8 | LangGraph multi-agent system |
| 9 | Evaluation framework |
| 10 | AI guardrails and governance |
| 11 | Logfire observability |
| 12 | Complete Streamlit frontend |
| 13 | Unit, integration and E2E testing |
| 14 | Docker and Terraform |
| 15 | AWS production deployment |
| 16 | CI/CD automation |
| 17 | Load testing and optimization |
| 18 | Horizontal scaling and production hardening |

Every milestone should have working code, tests, documentation, and a measurable outcome.

# 19. Final Project Goals

By completing Nyay AI, we aim to gain practical experience in:

**AI Engineering**
- Multiple RAG architectures
- LLM integrations
- Embeddings and vector databases
- LangChain and LangGraph
- Multi-agent orchestration
- Human-in-the-loop workflows

**AI Quality and Reliability**
- RAG evaluation
- Agent evaluation
- Hallucination detection
- Guardrails
- Governance
- Citation verification

**Backend Engineering**
- FastAPI
- Async Python
- PostgreSQL
- Supabase
- Redis
- API design
- Authentication and authorization

**DevOps and Cloud Engineering**
- Docker
- Terraform
- AWS
- ECS and Fargate
- ECR
- GitHub Actions
- CI/CD
- Cloud networking

**Production Engineering**
- Observability
- Distributed tracing
- Load testing
- Performance optimization
- Horizontal scaling
- Security
- Reliability engineering
- Cost optimization

---

# 20. Definition of Done

Nyay AI will be considered a complete end-to-end engineering project when:

- [ ] Users can securely register and log in.
- [ ] Users can upload and manage legal documents.
- [ ] Documents are processed and indexed automatically.
- [ ] Multiple RAG architectures are implemented and selectable.
- [ ] Multi-agent legal research workflows work end to end.
- [ ] Answers include traceable source citations.
- [ ] Evaluation pipelines measure RAG and agent quality.
- [ ] Guardrails and governance controls are operational.
- [ ] Logfire captures application and AI execution traces.
- [ ] Unit, integration, and E2E tests pass.
- [ ] Docker images are built and deployed through CI/CD.
- [ ] Infrastructure is provisioned using Terraform.
- [ ] Application is deployed on AWS.
- [ ] Load tests are executed and documented.
- [ ] Performance bottlenecks are identified and optimized.
- [ ] Horizontal scaling is demonstrated.
- [ ] Security and operational documentation are completed.

**The ultimate goal is not merely to build a legal chatbot. It is to engineer, deploy, evaluate, monitor, and scale a complete AI-native application using production-grade engineering practices.**

---

**Project Name:** Nyay AI

**Category:** AI Engineering / LegalTech / Agentic RAG

**Frontend:** Streamlit

**Backend:** FastAPI

**AI Framework:** LangChain + LangGraph

**Database & Authentication:** Supabase

**Observability:** Pydantic Logfire

**Cloud:** AWS

**Infrastructure:** Docker + Terraform + GitHub Actions
