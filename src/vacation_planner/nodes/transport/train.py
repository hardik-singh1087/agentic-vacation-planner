from vacation_planner.llm import get_llm
from vacation_planner.schemas import TransportOption
from vacation_planner.state import TripState
from vacation_planner.tools import search_web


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
