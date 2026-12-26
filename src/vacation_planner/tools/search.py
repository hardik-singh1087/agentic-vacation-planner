import os
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()


def search_web(query: str, max_results: int = 3) -> str:
    """Run a Tavily web search and return concise text results for LLM extraction."""
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        raise ValueError("TAVILY_API_KEY is missing in your .env file.")

    client = TavilyClient(api_key=api_key)
    response = client.search(query=query, max_results=max_results)

    snippets = []
    for item in response.get("results", []):
        title = item.get("title", "")
        content = item.get("content", "")
        url = item.get("url", "")
        snippets.append(f"- {title}: {content} (Source: {url})")

    return "\n".join(snippets)
