import asyncio
import hashlib
import json

from datetime import date, datetime
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from langchain_community.document_loaders import PyMuPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector
from database.database import get_database_url
from ingestion.metadata_parser import parse_metadata_file


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

DATA_DIR = Path("data")

DATABASE_URL = get_database_url()

COLLECTION_NAME = "legal_judgments"

EMBEDDING_MODEL = "text-embedding-3-small"

CHUNK_SIZE = 1500
CHUNK_OVERLAP = 200

BATCH_SIZE = 100          # chunks per add_documents call
MAX_CONCURRENT_CASES = 3  # judgments processed in parallel

DEFAULT_COURT = "Supreme Court of India"

# If a judgment has no neutral citation, use "NO-NC-<filename stem>" as the
# unique key instead of failing. Set to False to fail on missing citations.
ALLOW_SYNTHETIC_CITATION = True


# Async URL for SQLAlchemy
async_url = DATABASE_URL

if async_url.startswith("postgresql://"):
    async_url = async_url.replace(
        "postgresql://", "postgresql+asyncpg://", 1
    )

# Sync URL for LangChain PGVector
sync_url = DATABASE_URL

if sync_url.startswith("postgresql://"):
    sync_url = sync_url.replace(
        "postgresql://", "postgresql+psycopg://", 1
    )
elif sync_url.startswith("postgresql+asyncpg://"):
    sync_url = sync_url.replace(
        "postgresql+asyncpg://", "postgresql+psycopg://", 1
    )


engine = create_async_engine(async_url, pool_pre_ping=True)

embeddings = OpenAIEmbeddings(
    model=EMBEDDING_MODEL,
)

vector_store = PGVector(
    embeddings=embeddings,
    collection_name=COLLECTION_NAME,
    connection=sync_url,
    use_jsonb=True,
)

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    separators=["\n\n", "\n", ". ", " ", ""],
)


# --------------------------------------------------
# 0. HELPERS
# --------------------------------------------------

def json_default(value):
    """Make dates/datetimes JSON serializable (ISO format)."""
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    raise TypeError(
        f"Object of type {type(value).__name__} is not JSON serializable"
    )


def to_json(value) -> str:
    return json.dumps(value, default=json_default, ensure_ascii=False)


def to_date(value) -> date | None:
    """Normalize to datetime.date (asyncpg needs real dates for DATE columns)."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def to_int(value) -> int | None:
    """Normalize to int for Integer columns (asyncpg rejects numeric strings)."""
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


# --------------------------------------------------
# 1. DISCOVER METADATA FILES
# --------------------------------------------------

def discover_metadata_files(year: int) -> list[Path]:

    metadata_dir = DATA_DIR / str(year) / "metadata"

    if not metadata_dir.exists():
        raise FileNotFoundError(metadata_dir)

    return sorted(metadata_dir.glob("*.json"))


# --------------------------------------------------
# 2. FIND MATCHING ENGLISH PDF
# --------------------------------------------------

def find_matching_pdf(metadata_path: Path, year: int) -> Path:

    pdf_dir = DATA_DIR / str(year) / "pdfs"

    document_id = metadata_path.stem

    pdf_path = pdf_dir / f"{document_id}_EN.pdf"

    if not pdf_path.exists():
        raise FileNotFoundError(
            f"PDF not found: {pdf_path}"
        )

    return pdf_path


# --------------------------------------------------
# 3. METADATA NORMALIZATION (maps to the `cases` columns)
# --------------------------------------------------

def get_case_metadata(metadata: dict, year: int, metadata_path: Path) -> dict:

    neutral_citation = (
        metadata.get("neutral_citation")
        or metadata.get("nc_display")
    )

    if not neutral_citation:
        print(
            f"WARNING: no neutral citation in {metadata_path.name}. "
            f"Keys received: {sorted(metadata.keys())}"
        )

        if ALLOW_SYNTHETIC_CITATION:
            # Stable per-file key so the upsert still works and re-runs
            # don't duplicate. Replace later once real citations exist.
            neutral_citation = f"NO-NC-{metadata_path.stem}"

    return {
        "neutral_citation": neutral_citation,
        "case_title": metadata.get("case_title"),
        "citation_year": to_int(metadata.get("citation_year")) or year,
        "scr_citation": metadata.get("scr_citation"),
        "case_number": metadata.get("case_number"),
        "court": metadata.get("court") or DEFAULT_COURT,
        "decision_date": to_date(metadata.get("decision_date")),
        "judges": metadata.get("judges") or [],
        "bench_strength": to_int(
            metadata.get("bench_strength") or metadata.get("bench_size")
        ),
        "subject": metadata.get("subject"),
        "legal_issue": metadata.get("legal_issue"),
        "disposal_nature": metadata.get("disposal_nature"),
        "source_path": metadata.get("path"),
    }


# --------------------------------------------------
# 4. PDF EXTRACTION AND CHUNKING
# --------------------------------------------------

def extract_and_chunk(pdf_path: Path):

    loader = PyMuPDFLoader(str(pdf_path))

    pages = loader.load()

    if not pages:
        raise ValueError(f"No text extracted from {pdf_path}")

    chunks = text_splitter.split_documents(pages)

    if not chunks:
        raise ValueError(f"No chunks generated from {pdf_path}")

    return pages, chunks


# --------------------------------------------------
# 5. DATABASE PERSISTENCE
# --------------------------------------------------

async def persist_case_and_document(
    case_metadata: dict,
    pdf_path: Path,
    page_count: int,
) -> tuple[str, str]:

    # NULLs are distinct in a UNIQUE constraint, so a missing citation
    # would silently create duplicate case rows on every re-run.
    if not case_metadata.get("neutral_citation"):
        raise ValueError(
            f"Missing neutral_citation for {pdf_path.name}; "
            "cannot upsert case safely"
        )

    # cases.case_title is NOT NULL
    if not case_metadata.get("case_title"):
        raise ValueError(f"Missing case_title for {pdf_path.name}")

    pdf_hash = hashlib.sha256(pdf_path.read_bytes()).hexdigest()

    async with engine.begin() as connection:

        # Insert or update case.
        # id / created_at / updated_at have Python-side defaults in the ORM,
        # which raw SQL bypasses, so they are supplied here.
        result = await connection.execute(
            text("""
                INSERT INTO cases (
                    id,
                    neutral_citation,
                    case_title,
                    citation_year,
                    scr_citation,
                    case_number,
                    court,
                    decision_date,
                    judges,
                    bench_strength,
                    subject,
                    legal_issue,
                    disposal_nature,
                    source_path,
                    metadata_json,
                    created_at,
                    updated_at
                )
                VALUES (
                    gen_random_uuid(),
                    :neutral_citation,
                    :case_title,
                    :citation_year,
                    :scr_citation,
                    :case_number,
                    :court,
                    :decision_date,
                    CAST(:judges AS JSONB),
                    :bench_strength,
                    :subject,
                    :legal_issue,
                    :disposal_nature,
                    :source_path,
                    CAST(:metadata_json AS JSONB),
                    now(),
                    now()
                )
                ON CONFLICT (neutral_citation)
                DO UPDATE SET
                    case_title = EXCLUDED.case_title,
                    citation_year = EXCLUDED.citation_year,
                    scr_citation = EXCLUDED.scr_citation,
                    case_number = EXCLUDED.case_number,
                    court = EXCLUDED.court,
                    decision_date = EXCLUDED.decision_date,
                    judges = EXCLUDED.judges,
                    bench_strength = EXCLUDED.bench_strength,
                    subject = EXCLUDED.subject,
                    legal_issue = EXCLUDED.legal_issue,
                    disposal_nature = EXCLUDED.disposal_nature,
                    source_path = EXCLUDED.source_path,
                    metadata_json = EXCLUDED.metadata_json,
                    updated_at = now()
                RETURNING id
            """),
            {
                "neutral_citation": case_metadata["neutral_citation"],
                "case_title": case_metadata["case_title"],
                "citation_year": case_metadata.get("citation_year"),
                "scr_citation": case_metadata.get("scr_citation"),
                "case_number": case_metadata.get("case_number"),
                "court": case_metadata.get("court") or DEFAULT_COURT,
                "decision_date": case_metadata.get("decision_date"),
                "judges": to_json(case_metadata.get("judges") or []),
                "bench_strength": case_metadata.get("bench_strength"),
                "subject": case_metadata.get("subject"),
                "legal_issue": case_metadata.get("legal_issue"),
                "disposal_nature": case_metadata.get("disposal_nature"),
                "source_path": case_metadata.get("source_path")
                    or str(pdf_path),
                "metadata_json": to_json(case_metadata),
            },
        )

        case_uuid = result.scalar_one()

        # Insert or update document.
        # document_hash is globally UNIQUE in the model, so conflict on it alone.
        result = await connection.execute(
            text("""
                INSERT INTO documents (
                    id,
                    case_id,
                    source_filename,
                    document_hash,
                    language,
                    page_count,
                    extraction_status,
                    created_at
                )
                VALUES (
                    gen_random_uuid(),
                    :case_id,
                    :filename,
                    :document_hash,
                    'en',
                    :page_count,
                    'pending',
                    now()
                )
                ON CONFLICT (document_hash)
                DO UPDATE SET
                    case_id = EXCLUDED.case_id,
                    source_filename = EXCLUDED.source_filename,
                    page_count = EXCLUDED.page_count,
                    extraction_status = 'pending'
                RETURNING id
            """),
            {
                "case_id": case_uuid,
                "filename": pdf_path.name,
                "document_hash": pdf_hash,
                "page_count": page_count,
            },
        )

        document_uuid = result.scalar_one()

    return str(case_uuid), str(document_uuid)


async def set_extraction_status(document_id: str, status: str):

    async with engine.begin() as connection:
        await connection.execute(
            text("""
                UPDATE documents
                SET extraction_status = :status
                WHERE id = CAST(:document_id AS UUID)
            """),
            {"status": status, "document_id": document_id},
        )


# --------------------------------------------------
# 6. ADD CHUNKS TO PGVECTOR
# --------------------------------------------------

async def persist_vectors(
    chunks,
    case_metadata: dict,
    case_id: str,
    document_id: str,
):

    decision_date = case_metadata.get("decision_date")
    decision_year = decision_date.year if decision_date else None

    vector_documents = []
    ids = []

    for index, chunk in enumerate(chunks):

        chunk.metadata.update({
            "case_id": case_id,
            "document_id": document_id,
            "case_title": case_metadata.get("case_title"),
            "neutral_citation": case_metadata.get("neutral_citation"),
            "decision_year": decision_year,
            "subject": case_metadata.get("subject"),
            "language": "en",
            "chunk_index": index,
        })

        vector_documents.append(chunk)

        # Stable ids -> re-running ingestion overwrites instead of duplicating
        ids.append(f"{document_id}_{index}")

    # PGVector.add_documents is synchronous: run it in a worker thread
    # so the event loop isn't blocked, in batches to keep requests small.
    for start in range(0, len(vector_documents), BATCH_SIZE):
        end = start + BATCH_SIZE

        await asyncio.to_thread(
            vector_store.add_documents,
            documents=vector_documents[start:end],
            ids=ids[start:end],
        )


# --------------------------------------------------
# 7. INGEST ONE JUDGMENT
# --------------------------------------------------

async def ingest_judgment(metadata_path: Path, year: int):

    print(f"\nProcessing: {metadata_path.name}")

    # Parse metadata using your existing parser
    metadata = parse_metadata_file(metadata_path)

    case_metadata = get_case_metadata(metadata, year, metadata_path)

    # Find corresponding English PDF
    pdf_path = find_matching_pdf(metadata_path, year)

    # Extract and chunk PDF (CPU/disk bound -> run off the event loop)
    pages, chunks = await asyncio.to_thread(extract_and_chunk, pdf_path)

    # Insert case and document records
    case_id, document_id = await persist_case_and_document(
        case_metadata=case_metadata,
        pdf_path=pdf_path,
        page_count=len(pages),
    )

    # Insert embeddings into PGVector, tracking status on the document row
    try:
        await persist_vectors(
            chunks=chunks,
            case_metadata=case_metadata,
            case_id=case_id,
            document_id=document_id,
        )
    except Exception:
        await set_extraction_status(document_id, "failed")
        raise

    await set_extraction_status(document_id, "completed")

    result = {
        "case_id": case_id,
        "document_id": document_id,
        "citation": case_metadata.get("neutral_citation"),
        "pdf": pdf_path.name,
        "pages": len(pages),
        "chunks": len(chunks),
        "status": "success",
    }

    print(result)

    return result


# --------------------------------------------------
# 8. BATCH INGESTION (bounded concurrency)
# --------------------------------------------------

async def run_ingestion(year: int):

    metadata_files = discover_metadata_files(year)

    print(f"Year: {year}")
    print(f"Metadata files found: {len(metadata_files)}")

    semaphore = asyncio.Semaphore(MAX_CONCURRENT_CASES)

    successful = []
    failed = []

    async def worker(metadata_path: Path):
        async with semaphore:
            try:
                result = await ingest_judgment(
                    metadata_path=metadata_path,
                    year=year,
                )
                successful.append(result)

            except Exception as exc:
                print(f"FAILED: {metadata_path.name}: {exc!r}")
                failed.append({
                    "file": metadata_path.name,
                    "error": repr(exc),
                })

    await asyncio.gather(*(worker(p) for p in metadata_files))

    print("\n========== INGESTION REPORT ==========")
    print(f"Year: {year}")
    print(f"Total: {len(metadata_files)}")
    print(f"Successful: {len(successful)}")
    print(f"Failed: {len(failed)}")
    print("======================================")

    return {
        "year": year,
        "total": len(metadata_files),
        "successful": successful,
        "failed": failed,
    }


# --------------------------------------------------
# 9. ENTRY POINT
# --------------------------------------------------

async def main():



    try:
        await run_ingestion(2025)
        await run_ingestion(2024)

    finally:
        await engine.dispose()



if __name__ == "__main__":
    asyncio.run(main())