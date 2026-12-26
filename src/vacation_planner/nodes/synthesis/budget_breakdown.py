from vacation_planner.budget import calculate_budget
from vacation_planner.state import TripState


def budget_node(state: TripState) -> dict:
    """Select the cheapest valid transport & hotel and compute the 5-bucket budget."""
    transports = state.get("transport_options", [])
    hotels = state.get("hotel_options", [])
    preference = state.get("mode_preference", "auto")

    if preference != "auto":
        filtered = [t for t in transports if t.mode == preference]
        candidates = filtered if filtered else transports
    else:
        candidates = transports

    selected_transport = min(candidates, key=lambda t: t.estimated_fare) if candidates else None
    selected_hotel = min(hotels, key=lambda h: h.price_per_night) if hotels else None

    breakdown = calculate_budget(
        selected_transport=state.get("selected_transport"),
        selected_hotel=state.get("selected_hotel"),
        day_stops=state.get("day_stops", []),
        num_days=state["num_days"],
        user_budget=state["user_budget"],
    )


    return {
        "selected_transport": selected_transport,
        "selected_hotel": selected_hotel,
        "budget_breakdown": breakdown,
    }
