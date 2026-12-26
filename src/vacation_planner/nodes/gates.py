from langgraph.types import interrupt

from vacation_planner.schemas import TrainPreferences
from vacation_planner.state import TripState


def entry_gate_node(state: TripState) -> dict:
    """Pause #1: Ask planning order and upfront preferences before any API calls."""
    # If already provided (e.g., via UI form or resumed state), skip interrupting
    if state.get("planning_order") and state.get("train_preferences") is not None:
        return {}

    user_reply = interrupt(
        {
            "step": "entry_gate",
            "question": "How would you like to plan this trip?",
            "fields": {
                "planning_order": ["transport_first", "places_first"],
                "train_priority": ["fastest", "cheapest", "balanced"],
                "train_tier": ["2S", "SL", "3E", "3A", "2A", "1A", "CC", "EC", "any"],
            },
        }
    )

    planning_order = user_reply.get("planning_order", "transport_first")
    if planning_order not in ("transport_first", "places_first"):
        planning_order = "transport_first"

    prefs = TrainPreferences(
        priority=user_reply.get("train_priority", "balanced"),
        tier=user_reply.get("train_tier", "3A"),
    )

    return {
        "planning_order": planning_order,
        "train_preferences": prefs,
        "stage1_done": False,
    }


def stage1_review_node(state: TripState) -> dict:
    """Pause #2: Show Stage 1 results + live budget and let the user lock their choice."""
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

        chosen_mode = user_reply.get("selected_mode")
        updates: dict = {"stage1_done": True}

        if chosen_mode:
            match = next(
                (t for t in state.get("transport_options", []) if t.mode == chosen_mode),
                None,
            )
            if match:
                updates["selected_transport"] = match

        return updates

    # places_first flow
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
        "question": "Review places/events and optionally lock a timing or venue area for Stage 2.",
        "options": stops,
        "live_budget": breakdown.model_dump() if breakdown else None,
    }
    user_reply = interrupt(payload)

    return {
        "stage1_done": True,
        "locked_event_time": user_reply.get("locked_event_time") or None,
        "locked_event_area": user_reply.get("locked_event_area") or None,
    }
