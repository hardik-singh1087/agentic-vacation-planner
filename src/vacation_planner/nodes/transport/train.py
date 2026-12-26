from vacation_planner.llm import get_llm
from vacation_planner.schemas import TrainPreferences, TransportOption
from vacation_planner.state import TripState
from vacation_planner.tools import search_web


def train_node(state: TripState) -> dict:
    """Search train options tailored to priority, travel class, and optional event timing."""
    try:
        prefs: TrainPreferences = state.get("train_preferences") or TrainPreferences()
        event_time = state.get("locked_event_time")

        tier_query = "" if prefs.tier == "any" else f"{prefs.tier} class"
        priority_hint = {
            "fastest": "fastest train shortest duration superfast Vande Bharat Rajdhani Shatabdi",
            "cheapest": "cheapest lowest fare express mail train",
            "balanced": "best value regular express train fare duration",
        }[prefs.priority]
        timing_hint = f"arriving before {event_time}" if event_time else ""

        query = (
            f"{state['origin']} to {state['destination']} train {tier_query} "
            f"{priority_hint} {timing_hint} fare IRCTC duration"
        )
        raw = search_web(query, max_results=5)

        llm = get_llm().with_structured_output(TransportOption)
        option = llm.invoke(
            f"You are selecting the best Indian Railways train option from {state['origin']} "
            f"to {state['destination']} using these search results:\n\n{raw}\n\n"
            f"User priority: {prefs.priority}\n"
            f"Preferred travel class/tier: {prefs.tier}\n"
            f"Must arrive before: {event_time or 'No strict deadline'}\n\n"
            "Rules:\n"
            "- Set mode='train' and booking_site='IRCTC'.\n"
            "- Pick the option matching the requested tier if available.\n"
            "- If priority is 'fastest', strictly prefer the shortest duration over price.\n"
            "- If priority is 'cheapest', strictly prefer the lowest fare over duration.\n"
            "- In notes, include the train name/number, class selected, and approximate departure/arrival if present."
        )
        option.booking_url = "https://www.irctc.co.in/nget/train-search"
        return {"transport_options": [option]}
    except Exception as e:
        return {"errors": [f"train_node failed: {e}"]}
