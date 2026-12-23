import os
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
from ingestion import chunks, vectors

load_dotenv()

# Initialize Pinecone client
pc = Pinecone(
    api_key=os.getenv("PINECONE_API_KEY")
)

index_name = "agentic-rag"

# Create index only if it doesn't exist
if index_name not in pc.list_indexes().names():

    pc.create_index(
        name=index_name,
        dimension=384,
        metric="cosine",
        spec=ServerlessSpec(
            cloud="aws",
            region="us-east-1"
        )
    )

    print("Index created successfully")

else:
    print("Index already exists")

# Check index details
print(pc.describe_index(index_name))



# Connect to the existing index
index = pc.Index(index_name)

# Prepare records
records = []

for i, (chunk, vector) in enumerate(zip(chunks, vectors)):
    record = {
        "id": f"chunk_{i}",
        "values": vector,
        "metadata": {
            "text": chunk.page_content,
            "source": chunk.metadata["source"]
        }
    }

    records.append(record)

# Upload records to Pinecone
response = index.upsert(vectors=records)

print("Upsert response:", response)