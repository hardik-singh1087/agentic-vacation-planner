from src.llm import get_llm
from src.schemas import TransportOption
from src.state import TripState
from src.tools import build_bus_search_links, build_google_flights_url, search_web


def flight_node(state: TripState) -> dict:
    """Search flight fares, extract a TransportOption, and attach a Google Flights link."""
    try:
        query = (
            f"{state['origin']} to {state['destination']} one way flight price INR "
            f"{state['start_date']}"
        )
        raw = search_web(query, max_results=3)
        llm = get_llm().with_structured_output(TransportOption)
        option = llm.invoke(
            f"Extract the cheapest realistic flight option in INR from these results:\n\n{raw}\n\n"
            "Set mode='flight'. If exact duration isn't stated, give a realistic flight duration in hours."
        )
        option.booking_url = build_google_flights_url(
            state["origin"], state["destination"], state["start_date"]
        )
        option.booking_site = "Google Flights"
        return {"transport_options": [option]}
    except Exception as e:
        return {"errors": [f"flight_node failed: {e}"]}


def train_node(state: TripState) -> dict:
    """Search train options/fares and build a TransportOption for manual IRCTC booking."""
    try:
        query = (
            f"{state['origin']} to {state['destination']} train 3AC fare IRCTC duration"
        )
        raw = search_web(query, max_results=3)
        llm = get_llm().with_structured_output(TransportOption)
        option = llm.invoke(
            f"Extract the best practical train option (prefer 3AC or Express) in INR from these results:\n\n{raw}\n\n"
            "Set mode='train', booking_site='IRCTC', and put train number/class/station details in notes."
        )
        option.booking_url = "https://www.irctc.co.in/nget/train-search"
        return {"transport_options": [option]}
    except Exception as e:
        return {"errors": [f"train_node failed: {e}"]}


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
