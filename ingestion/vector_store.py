from langchain_community.document_loaders import PyMuPDFLoader
from langchain_core import documents
from rich import print
from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector
from database.database import get_database_url

file_path = Path("data/2026/pdfs/2026_1_1_23_EN.pdf")
loader = PyMuPDFLoader(str(file_path))
document_list = loader.load()

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1500,
    chunk_overlap=200,
    separators=["\n\n", "\n", ". ", " ", ""],
)

chunks = text_splitter.split_documents(document_list)
embeddings = OpenAIEmbeddings(
    model="text-embedding-3-small",
)


vector_store = PGVector(
    embeddings=embeddings,
    collection_name="legal_judgments",
    connection=get_database_url(),
    use_jsonb=True,
)

vector_store.add_documents(chunks) 