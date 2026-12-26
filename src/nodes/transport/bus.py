from src.llm import get_llm
from src.schemas import TransportOption
from src.state import TripState
from src.tools import build_bus_search_links, search_web


def bus_node(state: TripState) -> dict:
    """Search bus options/fares and attach deterministic redBus link."""
    try:
        query = (
            f"{state['origin']} to {state['destination']} AC sleeper bus ticket price INR duration"
        )
        raw = search_web(query, max_results=3)
        llm = get_llm().with_structured_output(TransportOption)
        option = llm.invoke(
            f"Extract the cheapest practical AC bus option in INR from these results:\n\n{raw}\n\n"
            "Set mode='bus' and mention bus type (e.g., AC Sleeper/Volvo) in notes."
        )
        bus_links = build_bus_search_links(state["origin"], state["destination"])
        option.booking_url = bus_links["redBus"]
        option.booking_site = "redBus"
        return {"transport_options": [option]}
    except Exception as e:
        return {"errors": [f"bus_node failed: {e}"]}
