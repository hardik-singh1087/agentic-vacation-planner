import operator
from typing import Annotated, Literal, Optional, TypedDict

from vacation_planner.schemas import BudgetBreakdown, DayStop, HotelOption, TransportOption


class TripState(TypedDict):
    # User Inputs 
    origin: str
    destination: str
    start_date: str               # YYYY-MM-DD
    num_days: int
    user_budget: float            # in INR
    mode_preference: Literal["auto", "flight", "train", "bus"]
    user_places: list[str]        # empty if Auto-Suggest mode; filled if BYOI

    # Parallel Research Outputs
    # Annotated + operator.add lets multiple parallel nodes append safely
    transport_options: Annotated[list[TransportOption], operator.add]
    hotel_options: Annotated[list[HotelOption], operator.add]
    day_stops: Annotated[list[DayStop], operator.add]

    # Selected Choices & Deterministic Math
    selected_transport: Optional[TransportOption]
    selected_hotel: Optional[HotelOption]
    budget_breakdown: Optional[BudgetBreakdown]

    # Final Output & Diagnostics
    final_summary: str
    errors: Annotated[list[str], operator.add]
