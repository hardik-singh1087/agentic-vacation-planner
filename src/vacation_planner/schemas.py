from typing import Literal, Optional
from pydantic import BaseModel, Field


class TransportOption(BaseModel):
    mode: Literal["flight", "train", "bus"]
    provider: str = Field(..., description="Airline, train name/number, or bus operator")
    booking_site: str = Field(..., description="Where to book, e.g., Google Flights, IRCTC, redBus")
    estimated_fare: float = Field(..., ge=0, description="One-way or round-trip total fare in INR")
    duration_hours: float = Field(..., gt=0, description="Approx travel time in hours")
    booking_url: Optional[str] = Field(None, description="Pre-filled deep link if available")
    notes: str = Field("", description="Extra info like station code, class, or bus tier")


class HotelOption(BaseModel):
    name: str
    area: str = Field(..., description="Neighborhood or proximity to center/station")
    price_per_night: float = Field(..., ge=0, description="Estimated nightly rate in INR")
    nights: int = Field(..., ge=1)
    booking_url: Optional[str] = None


class DayStop(BaseModel):
    time_of_day: Literal["morning", "afternoon", "evening"]
    place_name: str
    entry_fee: float = Field(0.0, ge=0, description="Entry fee per person in INR")
    notes: str = ""


class BudgetBreakdown(BaseModel):
    main_transit: float = 0.0
    stay: float = 0.0
    local_transit: float = 0.0
    activities: float = 0.0
    food_and_misc: float = 0.0
    total_cost: float = 0.0
    user_budget: float = 0.0
    is_over_budget: bool = False
    difference: float = 0.0  # positive = under budget, negative = over budget
