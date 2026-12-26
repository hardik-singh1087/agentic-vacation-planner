from typing import Optional
from pydantic import BaseModel, Field


class HotelOption(BaseModel):
    """Structured accommodation option returned by hotel_node."""

    name: str = Field(description="Hotel or stay property name")
    area: str = Field(description="Neighbourhood or landmark area")
    price_per_night: float = Field(gt=0, description="Nightly rate in INR")
    nights: int = Field(ge=1, description="Number of nights")
    notes: Optional[str] = Field(default=None, description="Rating or key amenities")
