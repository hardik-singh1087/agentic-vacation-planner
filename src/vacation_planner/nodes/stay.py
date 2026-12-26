from typing import List
from pydantic import BaseModel, Field

from vacation_planner.llm import get_llm
from vacation_planner.schemas import HotelOption
from vacation_planner.state import TripState
from vacation_planner.tools import search_web


class HotelListOutput(BaseModel):
    hotels: List[HotelOption] = Field(..., min_length=1, max_length=2)


def hotel_node(state: TripState) -> dict:
    """Search budget/mid-range hotels in the destination."""
    try:
        nights = max(1, state["num_days"] - 1)
        area = state.get("locked_event_area")
        area_hint = f"near {area}" if area else ""

        # If Stage 1 locked transport, hint the remaining nightly budget
        transport = state.get("selected_transport")
        remaining = state["user_budget"] - transport.estimated_fare if transport else state["user_budget"]
        nightly_cap = max(500, int((remaining * 0.5) / nights))
        budget_hint = f"under INR {nightly_cap} per night" if transport else "price per night INR"

        query = f"best budget mid-range hotels in {state['destination']} {area_hint} {budget_hint}"
        raw = search_web(query, max_results=3)

        llm = get_llm().with_structured_output(HotelListOutput)
        result = llm.invoke(
            f"Extract 1 to 2 realistic hotel options in INR from these results:\n\n{raw}\n\n"
            f"Preferred area: {area or 'Central / well-connected'}\n"
            f"Target max price per night: INR {nightly_cap}\n"
            f"Set nights={nights} for each option."
        )
        return {"hotel_options": result.hotels}
    except Exception as e:
        return {"errors": [f"hotel_node failed: {e}"]}

