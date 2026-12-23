from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

# Initialize the LLM
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0,
    max_retries=2,
    timeout=30
)

# Test the LLM
if __name__ == "__main__":

    response = llm.invoke(
        "who won yesterday match between inda vs srilanka?"
    )

    print(response.content)