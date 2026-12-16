
import os

from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import ChatOpenAI
from langchain_neo4j import Neo4jGraph, LLMGraphTransformer
from rich import print
load_dotenv()

# 1. Connect to Neo4j
graph = Neo4jGraph(
    url=os.environ["NEO4J_URI"],
    username=os.environ["NEO4J_USERNAME"],
    password=os.environ["NEO4J_PASSWORD"],
)

# 2. Load PDF
loader = PyPDFLoader("data/2026/pdfs/2026_1_1_23_EN.pdf")
documents = loader.load()

# 3. Split into chunks
splitter = RecursiveCharacterTextSplitter(
    chunk_size=3000,
    chunk_overlap=300,
)

chunks = splitter.split_documents(documents)

# 4. Configure LLM
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0,
)

# 5. Define graph extraction rules
transformer = LLMGraphTransformer(
    llm=llm,
    allowed_nodes=[
        "Court",
        "Judge",
        "Case",
        "Judgment",
        "Act",
        "LegalSection",
        "LegalPrinciple",
        "Person",
        "Organization",
    ],
    allowed_relationships=[
        ("Court", "DELIVERED", "Judgment"),
        ("Judge", "PRESIDED_OVER", "Case"),
        ("Judgment", "DECIDES", "Case"),
        ("Judgment", "CITES", "Judgment"),
        ("Judgment", "INTERPRETS", "LegalSection"),
        ("LegalSection", "BELONGS_TO", "Act"),
        ("Judgment", "DISCUSSES", "LegalPrinciple"),
        ("Person", "PARTY_TO", "Case"),
    ],
    strict_mode=True,
)

# 6. Extract entities and relationships
graph_documents = transformer.convert_to_graph_documents(chunks)

print(f"Processed chunks: {len(chunks)}")
print(f"Generated graph documents: {len(graph_documents)}")

# 7. Save into Neo4j
graph.add_graph_documents(
    graph_documents,
    include_source=True,
)

print("Graph ingestion completed!")
