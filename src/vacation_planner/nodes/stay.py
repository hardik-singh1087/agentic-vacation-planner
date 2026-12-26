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
        query = f"best budget mid range hotels in {state['destination']} price per night INR"
        raw = search_web(query, max_results=3)
        llm = get_llm().with_structured_output(HotelListOutput)
        result = llm.invoke(
            f"Extract 1 to 2 realistic hotel options in INR from these results:\n\n{raw}\n\n"
            f"Set nights={nights} for each option."
        )
        return {"hotel_options": result.hotels}
    except Exception as e:
        return {"errors": [f"hotel_node failed: {e}"]}
