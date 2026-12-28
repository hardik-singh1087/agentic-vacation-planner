from langgraph.types import interrupt

from vacation_planner.schemas.gates import PLANNING_ORDERS
from vacation_planner.state import TripState
from vacation_planner.utils.input_parser import (
    parse_entry_reply,
    parse_places_review,
    parse_transport_review,
)


def entry_gate_node(state: TripState) -> dict:
    """Pause #1: Ask planning order (and transport prefs if transport_first)."""
    if state.get("planning_order"):
        return {}

    user_reply = interrupt(
        {
            "step": "entry_gate",
            "question": "How would you like to plan this trip?",
            "fields": {"planning_order": PLANNING_ORDERS},
        }
    )

    order, train_prefs = parse_entry_reply(user_reply)
    updates: dict = {
        "planning_order": order,
        "stage1_done": False,
    }
    if train_prefs is not None:
        updates["train_preferences"] = train_prefs
    return updates


def stage1_review_node(state: TripState) -> dict:
    """Pause #2: Show Stage 1 results + live budget and capture Stage 2 constraints."""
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
        user_reply = interrupt(
            {
                "step": "stage1_review",
                "question": "Review transport options and lock your choice before searching hotels & places.",
                "options": options,
                "live_budget": breakdown.model_dump() if breakdown else None,
            }
        )

        selected_mode = parse_transport_review(user_reply, options)
        updates: dict = {"stage1_done": True}
        if selected_mode:
            match = next(
                (t for t in state.get("transport_options", []) if t.mode == selected_mode),
                None,
            )
            if match:
                updates["selected_transport"] = match
        return updates

    stops = [
        {
            "place_name": s.place_name,
            "time_of_day": s.time_of_day,
            "entry_fee": s.entry_fee,
            "notes": s.notes,
        }
        for s in state.get("day_stops", [])
    ]
    user_reply = interrupt(
        {
            "step": "stage1_review",
            "question": "Review places/events, optionally lock timing/area, and share your transport preferences for Stage 2.",
            "options": stops,
            "live_budget": breakdown.model_dump() if breakdown else None,
        }
    )

    locked_time, locked_area, train_prefs = parse_places_review(user_reply, stops)
    return {
        "stage1_done": True,
        "locked_event_time": locked_time,
        "locked_event_area": locked_area,
        "train_preferences": train_prefs,
    }
