from typing import Literal, Optional
from pydantic import BaseModel, Field


class TransportOption(BaseModel):
    """Structured travel option returned by flight, train, or bus nodes."""

    mode: Literal["flight", "train", "bus"] = Field(description="Transport mode")
    provider: str = Field(description="Airline, train service, or bus operator name")
    estimated_fare: float = Field(gt=0, description="Estimated one-way fare in INR")
    duration_hours: float = Field(gt=0, description="Approximate travel duration in hours")
    booking_site: Optional[str] = Field(default=None, description="Platform name for booking")
    booking_url: Optional[str] = Field(default=None, description="Pre-filled deep link or search URL")
    notes: Optional[str] = Field(default=None, description="Class, bus type, or station details")

class TrainPreferences(BaseModel):
    """User preferences specifically for train search."""

    priority: Literal["fastest", "cheapest", "balanced"] = Field(
        default="balanced",
        description="Whether to optimize for shortest duration, lowest fare, or a balance",
    )
    tier: Literal["2S", "SL", "3E", "3A", "2A", "1A", "CC", "EC", "any"] = Field(
        default="3A",
        description="Preferred Indian Railways travel class",
    )
