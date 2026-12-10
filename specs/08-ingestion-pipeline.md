Build a reusable ingestion pipeline to process Supreme Court judgment data for multiple years and store it in PostgreSQL with vector embeddings for semantic retrieval.

The pipeline should support processing a year by passing the year as input, without manually processing individual judgment files.

2. Data Sources

The source dataset contains two types of files:

Metadata JSON: Contains case information, citations, case details, judgment dates, and source references.

Judgment PDFs: Contains the full judgment text.

Expected directory structure:

data/
├── 2024/
│   ├── metadata/
│   └── pdfs/
├── 2025/
│   ├── metadata/
│   └── pdfs/
└── 2026/
    ├── metadata/
    └── pdfs/

PDF files are matched with their corresponding metadata JSON using the document filename.

3. Ingestion Pipeline

The ingestion pipeline performs the following steps:

Discover metadata files — Find all JSON files for the requested year.

Parse metadata — Extract and normalize case information using the metadata parser.

Match judgment PDF — Identify the corresponding English judgment PDF.

Extract judgment text — Load PDF content using PyMuPDFLoader.

Split into chunks — Use RecursiveCharacterTextSplitter to create smaller text segments.

Attach metadata — Add relevant case identifiers and metadata to each chunk.

Generate embeddings — Generate vector embeddings using text-embedding-3-small.

Store data — Persist case/document information in PostgreSQL and chunks with embeddings in the PGVector collection.