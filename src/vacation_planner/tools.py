import os
from typing import Optional
from urllib.parse import quote_plus

from dotenv import load_dotenv
from tavily import TavilyClient

# Load .env once when this module is imported
load_dotenv()

_tavily_client: Optional[TavilyClient] = None


def get_tavily_client() -> TavilyClient:
    """Lazily initialize and reuse a single TavilyClient instance."""
    global _tavily_client
    if _tavily_client is None:
        api_key = os.getenv("TAVILY_API_KEY")
        _tavily_client = TavilyClient(api_key=api_key) if api_key else TavilyClient()
    return _tavily_client


def search_web(query: str, max_results: int = 4) -> str:
    """Run a basic Tavily search (1 credit/call) and return formatted text snippets."""
    client = get_tavily_client()
    response = client.search(
        query=query,
        search_depth="basic",
        max_results=max_results,
    )

    results = response.get("results", [])
    if not results:
        return "No relevant web results found."

    formatted = []
    for i, item in enumerate(results, start=1):
        title = item.get("title", "Untitled")
        url = item.get("url", "")
        content = item.get("content", "").strip()
        formatted.append(f"[{i}] {title}\nURL: {url}\nSummary: {content}")

    return "\n\n".join(formatted)


def build_google_flights_url(
    origin: str,
    destination: str,
    start_date: str,
    adults: int = 1,
) -> str:
    """Build a pre-filled Google Flights search URL in INR."""
    query = f"Flights from {origin} to {destination} on {start_date} one way"
    if adults > 1:
        query += f" for {adults} adults"
    return f"https://www.google.com/travel/flights?q={quote_plus(query)}&curr=INR"


def build_skyscanner_url(
    origin_code: str,
    dest_code: str,
    start_date: str,
    adults: int = 1,
) -> str:
    """Build a Skyscanner India deep link (requires 3-letter IATA codes & YYYY-MM-DD)."""
    dep = start_date.replace("-", "")[2:]  # '2026-12-28' -> '261228'
    return (
        f"https://www.skyscanner.co.in/transport/flights/"
        f"{origin_code.lower()}/{dest_code.lower()}/{dep}/?adults={adults}&cabinclass=economy"
    )


def build_bus_search_links(origin: str, destination: str) -> dict[str, str]:
    """Return quick search/booking links for major Indian bus aggregators."""
    o = quote_plus(origin.strip())
    d = quote_plus(destination.strip())
    return {
        "redBus": f"https://www.redbus.in/bus-tickets/{o.lower()}-to-{d.lower()}",
        "AbhiBus": f"https://www.abhibus.com/bus_tickets/{o.lower()}-to-{d.lower()}",
    }
