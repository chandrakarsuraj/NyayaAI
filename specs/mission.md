# NyayaAI Mission

## Mission

Build a reliable AI-powered legal research and assistance platform focused on Indian law. NyayaAI should help people ask questions in natural language and receive clear, useful answers grounded in relevant legal source documents.

NyayaAI is a legal information and research tool—not a substitute for a qualified advocate, legal opinion, or professional representation.

## Product principles

1. **Ground answers in sources** — Prefer answers supported by retrieved legal documents. Show citations or source references wherever possible.
2. **Be transparent about uncertainty** — Say when evidence is insufficient, sources conflict, or a question needs professional legal advice. Never invent statutes, judgments, sections, quotations, or citations.
3. **Prioritize correctness over confidence** — An honest "I couldn't verify this" is better than a plausible but unsupported answer.
4. **Make legal information understandable** — Explain legal language in plain language while preserving the meaning of the source.
5. **Protect user data** — Minimize collection, secure stored data, enforce access controls, and avoid exposing one user's information to another.
6. **Build incrementally** — Start with a narrow, testable use case and improve it through evaluation before adding advanced RAG or agent features.
7. **Measure quality** — Evaluate retrieval relevance, citation correctness, answer faithfulness, latency, reliability, and cost.

## Initial product scope

The first version should:

- Accept a user's legal question through a simple chat interface.
- Retrieve relevant passages from a curated collection of Indian legal documents.
- Generate an answer using retrieved context.
- Display the supporting sources so users can inspect the underlying material.
- Clearly communicate limitations when the available documents do not support an answer.
- Provide a foundation for testing, observability, deployment, and future scaling.

## Out of scope for the initial version

- Guaranteeing legal outcomes or providing a definitive legal opinion.
- Replacing lawyers, courts, or official government sources.
- Automatically filing cases, submitting forms, or taking legal action.
- Supporting every Indian law, language, court, and document type from day one.
- Adding autonomous legal agents before the basic retrieval and citation workflow is reliable.

## Definition of a successful first release

A user can ask a question within the supported legal-document collection, receive a readable answer, inspect relevant source passages, and understand when the system lacks enough evidence. The application is covered by automated tests and basic quality evaluation, has observable failures, and can be deployed reproducibly.
