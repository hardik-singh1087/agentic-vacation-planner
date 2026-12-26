from typing import List
from pydantic import BaseModel, Field

from vacation_planner.llm import get_llm
from vacation_planner.schemas import DayStop
from vacation_planner.state import TripState
from vacation_planner.tools import search_web


class DayStopListOutput(BaseModel):
    stops: List[DayStop] = Field(..., min_length=1)


def places_node(state: TripState) -> dict:
    """Build day stops either from user-provided places (BYOI) or auto-suggest."""
    try:
        if state.get("user_places"):
            places_hint = ", ".join(state["user_places"])
            query = f"{state['destination']} entry fee timings for {places_hint}"
            instruction = (
                f"Organize these user-requested places into a realistic {state['num_days']}-day plan "
                f"(morning/afternoon/evening): {places_hint}."
            )
        else:
            query = f"top places to visit in {state['destination']} entry fee INR"
            instruction = (
                f"Suggest a realistic {state['num_days']}-day itinerary "
                f"(morning/afternoon/evening stops) for {state['destination']}."
            )

        raw = search_web(query, max_results=4)
        llm = get_llm().with_structured_output(DayStopListOutput)
        result = llm.invoke(
            f"{instruction}\n\nUse these search results for accurate entry fees in INR:\n\n{raw}"
        )
        return {"day_stops": result.stops}
    except Exception as e:
        return {"errors": [f"places_node failed: {e}"]}
