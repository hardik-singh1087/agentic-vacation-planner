from urllib.parse import quote_plus


def build_google_flights_url(origin: str, destination: str, start_date: str) -> str:
    """Build a pre-filled Google Flights search URL in INR."""
    query = quote_plus(f"Flights from {origin} to {destination} on {start_date} one way")
    return f"https://www.google.com/travel/flights?q={query}&curr=INR"
