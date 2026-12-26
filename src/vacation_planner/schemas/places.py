from typing import Literal, Optional
from pydantic import BaseModel, Field


class DayStop(BaseModel):
    """Single itinerary stop returned by places_node."""

    place_name: str = Field(description="Attraction or landmark name")
    time_of_day: Literal["morning", "afternoon", "evening"] = Field(
        description="Recommended slot of the day"
    )
    entry_fee: float = Field(ge=0, default=0.0, description="Estimated entry fee in INR (0 if free)")
    notes: Optional[str] = Field(default=None, description="Short tip or highlight")
