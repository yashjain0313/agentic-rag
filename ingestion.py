import os

os.environ["USER_AGENT"] = "AgenticRAG/1.0"

import bs4
from langchain_community.document_loaders import WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings

urls = [
    "https://docs.langchain.com/oss/python/langgraph/overview",
    "https://docs.langchain.com/oss/python/langgraph/graph-api",
    "https://docs.langchain.com/oss/python/langgraph/persistence"
]

# Initialize document loader
os.environ["USER_AGENT"] = "AgenticRAG/1.0"

loader = WebBaseLoader(
    web_paths=urls,
    bs_kwargs={
        "parse_only": bs4.SoupStrainer("main")
    },
    bs_get_text_kwargs={
        "separator": "\n",
        "strip": True
    },
    raise_for_status=True
)

# Load documents
documents = loader.load()

# Initialize text splitter
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=150
)

# Split documents into smaller chunks
chunks = text_splitter.split_documents(documents)

print("Total documents:", len(documents))
print("Total chunks:", len(chunks))

# Inspect the first chunk
print(chunks[0].page_content)
print(chunks[0].metadata)

print("Chunk length:", len(chunks[0].page_content))

print("Total documents:", len(documents))

# Inspect first document
print(documents[0].page_content[:500])

print(documents[0].metadata)


# Initialize the embedding model
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True}
)

# Extract text from all chunks
texts = [chunk.page_content for chunk in chunks]

# Generate embeddings
vectors = embeddings.embed_documents(texts)

# Verify generated embeddings
print("Total vectors:", len(vectors))
print("Embedding dimensions:", len(vectors[0]))
print("First 10 values:", vectors[0][:10])