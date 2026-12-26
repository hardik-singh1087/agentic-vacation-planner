def build_bus_search_links(origin: str, destination: str) -> dict[str, str]:
    """Build deterministic search URLs for Indian bus platforms."""
    o_slug = origin.strip().lower().replace(" ", "-")
    d_slug = destination.strip().lower().replace(" ", "-")
    return {
        "redBus": f"https://www.redbus.in/bus-tickets/{o_slug}-to-{d_slug}",
    }
