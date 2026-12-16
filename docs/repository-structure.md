LawSetu/
│
├── frontend/             # Service 1
│   ├── src/
│   ├── tests/
│   ├── build/
│   ├── pyproject.toml
│   └── uv.lock
│
├── backend/              # Service 2
│   ├── src/
│   ├── tests/
│   ├── build/
│   ├── pyproject.toml
│   └── uv.lock
│
├── rag/                  # Internal Python package
│   ├── src/
│   ├── tests/
│   └── pyproject.toml
│
├── datamodel/            # Shared Python package
│   ├── src/
│   ├── migrations/
│   └── pyproject.toml
│
├── ingestion/            # On-demand ingestion job
│   ├── src/
│   ├── tests/
│   └── pyproject.toml
│
├── infrastructure/
│   └── terraform/
│
├── .github/
│   └── workflows/
│
├── specs/
├── CLAUDE.md
└── README.md