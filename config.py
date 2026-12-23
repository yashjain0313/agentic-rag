import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Retrieve API keys
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# Validate API keys
if not all([GROQ_API_KEY, PINECONE_API_KEY, TAVILY_API_KEY]):
    raise ValueError("One or more API keys are missing")

print("All API keys loaded successfully")