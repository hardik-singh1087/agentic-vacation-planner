from typing import Literal

from langgraph.types import interrupt
from pydantic import BaseModel, Field

from vacation_planner.llm import get_llm
from vacation_planner.schemas import TrainPreferences
from vacation_planner.state import TripState


class PlanningOrderChoice(BaseModel):
    """Normalized planning order from free-text user input."""

    planning_order: Literal["transport_first", "places_first"] = Field(
        default="transport_first",
        description="Whether to plan transport first or places/events first; fix typos like 'plaaces first' -> 'places_first'",
    )


class TransportPreferencesInput(BaseModel):
    """Normalized transport preferences parsed from free-text user input."""

    train_priority: Literal["fastest", "cheapest", "balanced"] = Field(
        default="balanced",
        description="Optimization goal; fix typos like 'fasted' -> 'fastest'",
    )
    train_tier: Literal["2S", "SL", "3E", "3A", "2A", "1A", "CC", "EC", "any"] = Field(
        default="3A",
        description="Indian Railways class code (e.g., 3E, 3A, SL, 2A, 1A, CC, EC, 2S, or any)",
    )


class TransportReviewSelection(BaseModel):
    """Normalized user selection for transport_first Stage 1 review."""

    selected_mode: Literal["flight", "train", "bus"] | None = Field(
        default=None,
        description=(
            "The transport mode the user wants to lock in. "
            "Fix typos/phrases (e.g., 'trane' -> 'train', 'cheapest' -> pick the lowest-fare mode from options). "
            "Leave null if the user didn't pick one."
        ),
    )


class PlacesReviewSelection(BaseModel):
    """Normalized event timing/area + transport preferences for places_first Stage 1 review."""

    locked_event_time: str | None = Field(
        default=None,
        description="Arrival deadline or event start time normalized to 24h HH:MM if mentioned, else null",
    )
    locked_event_area: str | None = Field(
        default=None,
        description="Venue, landmark, or neighbourhood name for finding nearby hotels, else null",
    )
    train_priority: Literal["fastest", "cheapest", "balanced"] = Field(
        default="balanced",
        description="Train optimization goal; fix typos like 'fasted' -> 'fastest'",
    )
    train_tier: Literal["2S", "SL", "3E", "3A", "2A", "1A", "CC", "EC", "any"] = Field(
        default="3A",
        description="Indian Railways class code (e.g., 3E, 3A, SL, 2A, 1A, CC, EC, 2S, or any)",
    )


def entry_gate_node(state: TripState) -> dict:
    """Pause #1: Ask planning order (and transport preferences only if transport_first)."""
    if state.get("planning_order"):
        return {}

    user_reply = interrupt(
        {
            "step": "entry_gate",
            "question": "How would you like to plan this trip?",
            "fields": {
                "planning_order": ["transport_first", "places_first"],
            },
        }
    )

    order_llm = get_llm().with_structured_output(PlanningOrderChoice)
    parsed_order = order_llm.invoke(
        "Determine whether the user wants to plan 'transport_first' or 'places_first'. "
        "Fix typos like 'plaaces first' -> 'places_first'. Default to 'transport_first' if unclear.\n\n"
        f"User input: {user_reply}"
    )

    updates: dict = {
        "planning_order": parsed_order.planning_order,
        "stage1_done": False,
    }

    if parsed_order.planning_order == "transport_first":
        prefs_llm = get_llm().with_structured_output(TransportPreferencesInput)
        parsed_prefs = prefs_llm.invoke(
            "Normalize the user's transport preferences into the exact schema fields. "
            "Fix typos and casing (e.g., 'fasted' -> 'fastest', '3e' -> '3E'). "
            "If a field is missing or unclear, use the schema default.\n\n"
            f"User input: {user_reply}"
        )
        updates["train_preferences"] = TrainPreferences(
            priority=parsed_prefs.train_priority,
            tier=parsed_prefs.train_tier,
        )

    return updates


def stage1_review_node(state: TripState) -> dict:
    """Pause #2: Show Stage 1 results + live budget and parse the user's choice with an LLM."""
    order = state.get("planning_order", "transport_first")
    breakdown = state.get("budget_breakdown")

    if order == "transport_first":
        options = [
            {
                "mode": t.mode,
                "provider": t.provider,
                "fare": t.estimated_fare,
                "duration_hours": t.duration_hours,
                "notes": t.notes,
            }
            for t in state.get("transport_options", [])
        ]
        payload = {
            "step": "stage1_review",
            "question": "Review transport options and lock your choice before searching hotels & places.",
            "options": options,
            "live_budget": breakdown.model_dump() if breakdown else None,
        }
        user_reply = interrupt(payload)

        llm = get_llm().with_structured_output(TransportReviewSelection)
        parsed = llm.invoke(
            "Determine which transport mode the user wants to lock in from the available options.\n"
            "Fix typos (e.g., 'trane' -> 'train', 'flicht' -> 'flight') and interpret natural language "
            "(e.g., 'cheapest', 'fastest', 'option 2', or a provider name).\n"
            f"Available options: {options}\n"
            f"User input: {user_reply}"
        )

        updates: dict = {"stage1_done": True}
        if parsed.selected_mode:
            match = next(
                (t for t in state.get("transport_options", []) if t.mode == parsed.selected_mode),
                None,
            )
            if match:
                updates["selected_transport"] = match

        return updates

    # places_first flow: now ask for event timing/area AND transport preferences for Stage 2
    stops = [
        {
            "place_name": s.place_name,
            "time_of_day": s.time_of_day,
            "entry_fee": s.entry_fee,
            "notes": s.notes,
        }
        for s in state.get("day_stops", [])
    ]
    payload = {
        "step": "stage1_review",
        "question": "Review places/events, optionally lock timing/area, and share your transport preferences for Stage 2.",
        "options": stops,
        "live_budget": breakdown.model_dump() if breakdown else None,
    }
    user_reply = interrupt(payload)

    llm = get_llm().with_structured_output(PlacesReviewSelection)
    parsed = llm.invoke(
        "Extract:\n"
        "1. Any arrival deadline / event timing (normalize to 24h HH:MM, or null if skipped).\n"
        "2. Any venue area or landmark mentioned (or null if skipped).\n"
        "3. Train priority ('fastest', 'cheapest', 'balanced') and tier ('2S', 'SL', '3E', '3A', '2A', '1A', 'CC', 'EC', 'any'). "
        "Fix typos like 'fasted' -> 'fastest' or '3e' -> '3E'. Use defaults if missing.\n\n"
        f"Places/events found: {stops}\n"
        f"User input: {user_reply}"
    )

    return {
        "stage1_done": True,
        "locked_event_time": parsed.locked_event_time,
        "locked_event_area": parsed.locked_event_area,
        "train_preferences": TrainPreferences(
            priority=parsed.train_priority,
            tier=parsed.train_tier,
        ),
    }
