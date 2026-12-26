from vacation_planner.llm import get_llm
from vacation_planner.schemas import TransportOption
from vacation_planner.state import TripState
from vacation_planner.tools import build_google_flights_url, search_web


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
