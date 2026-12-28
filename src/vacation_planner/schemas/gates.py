from typing import Literal

from pydantic import BaseModel, Field

PLANNING_ORDERS = ["transport_first", "places_first"]
TRAIN_PRIORITIES = ["fastest", "cheapest", "balanced"]
TRAIN_TIERS = ["2S", "SL", "3E", "3A", "2A", "1A", "CC", "EC", "any"]
TRANSPORT_MODES = ["flight", "train", "bus"]


class PlanningOrderChoice(BaseModel):
    """Normalized planning order from free-text user input."""

    planning_order: Literal["transport_first", "places_first"] = Field(
        default="transport_first",
        description="Whether to plan transport first or places/events first",
    )


class TransportPreferencesInput(BaseModel):
    """Normalized transport preferences parsed from free-text user input."""

    train_priority: Literal["fastest", "cheapest", "balanced"] = Field(
        default="balanced",
        description="Optimization goal; fix typos like 'fasted' -> 'fastest'",
    )
    train_tier: Literal["2S", "SL", "3E", "3A", "2A", "1A", "CC", "EC", "any"] = Field(
        default="3A",
        description="Indian Railways class code (2S, SL, 3E, 3A, 2A, 1A, CC, EC, or any)",
    )


class TransportReviewSelection(BaseModel):
    """Normalized user selection for transport_first Stage 1 review."""

    selected_mode: Literal["flight", "train", "bus"] | None = Field(
        default=None,
        description=(
            "Transport mode to lock in. Interpret phrases like 'cheapest', "
            "'fastest', 'option 2', or provider names. Null if none chosen."
        ),
    )


class PlacesReviewSelection(BaseModel):
    """Normalized event timing/area + transport preferences for places_first Stage 1 review."""

    locked_event_time: str | None = Field(
        default=None,
        description="Arrival deadline or event start time in 24h HH:MM, or null if skipped",
    )
    locked_event_area: str | None = Field(
        default=None,
        description="Venue, landmark, or neighbourhood for nearby hotels, or null if skipped",
    )
    train_priority: Literal["fastest", "cheapest", "balanced"] = Field(
        default="balanced",
        description="Train optimization goal",
    )
    train_tier: Literal["2S", "SL", "3E", "3A", "2A", "1A", "CC", "EC", "any"] = Field(
        default="3A",
        description="Indian Railways class code",
    )
