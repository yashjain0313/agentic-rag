from dotenv import load_dotenv
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_pinecone import PineconeVectorStore

load_dotenv()

# Initialize the same embedding model
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True}
)

# Connect to the existing Pinecone index
vector_store = PineconeVectorStore(
    index_name="agentic-rag",
    embedding=embeddings,
    text_key="text"
)

# Create retriever
retriever = vector_store.as_retriever(
    search_type="similarity",
    search_kwargs={"k": 4}
)

if __name__ == "__main__":

    question = "What is checkpointing in LangGraph?"

    # documents = retriever.invoke(question)

    # for doc in documents:
    #     print("Content:", doc.page_content)
    #     print("Metadata:", doc.metadata)
    #     print("-" * 50)