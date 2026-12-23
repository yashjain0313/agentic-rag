from dotenv import load_dotenv
from langchain_tavily import TavilySearch


load_dotenv()

# Initialize Tavily search tool
web_search = TavilySearch(
    max_results=3,
    search_depth="basic"
)

# Test web search
if __name__ == "__main__":

    response = web_search.invoke({
        "query":"who won yesterday match between inda vs srilanka? ,which is happened on 16h December 2026"
    })

    for result in response["results"]:
        print("Title:", result["title"])
        print("URL:", result["url"])
        print("Content:", result["content"])
        print("-" * 50)