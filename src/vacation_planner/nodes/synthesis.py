from vacation_planner.budget import calculate_budget
from vacation_planner.state import TripState


def budget_node(state: TripState) -> dict:
    """Pick the cheapest transport (or preferred mode) and compute the 5-bucket budget."""
    transports = state.get("transport_options", [])
    hotels = state.get("hotel_options", [])
    stops = state.get("day_stops", [])

    pref = state.get("mode_preference", "auto")
    selected_transport = None
    if transports:
        if pref != "auto":
            matching = [t for t in transports if t.mode == pref]
            candidates = matching if matching else transports
        else:
            candidates = transports
        selected_transport = min(candidates, key=lambda t: t.estimated_fare)

    selected_hotel = (
        min(hotels, key=lambda h: h.price_per_night) if hotels else None
    )

    breakdown = calculate_budget(
        selected_transport=selected_transport,
        selected_hotel=selected_hotel,
        day_stops=stops,
        num_days=state["num_days"],
        user_budget=state["user_budget"],
    )

    return {
        "selected_transport": selected_transport,
        "selected_hotel": selected_hotel,
        "budget_breakdown": breakdown,
    }


def summary_node(state: TripState) -> dict:
    """Generate a clean readable summary from the finalized state."""
    b = state.get("budget_breakdown")
    t = state.get("selected_transport")
    h = state.get("selected_hotel")

    status = "UNDER BUDGET" if b and not b.is_over_budget else "OVER BUDGET"
    diff = abs(b.difference) if b else 0.0

    summary_lines = [
        f"Trip Plan: {state['origin']} -> {state['destination']} ({state['num_days']} days)",
        f"Recommended Transport: {t.mode.upper()} — {t.provider} (INR {t.estimated_fare:,.0f})" if t else "Recommended Transport: N/A",
        f"Recommended Stay: {h.name}, {h.area} (INR {h.price_per_night:,.0f}/night x {h.nights} nights)" if h else "Recommended Stay: N/A",
        f"Total Estimated Cost: INR {b.total_cost:,.0f} vs Budget INR {b.user_budget:,.0f} ({status} by INR {diff:,.0f})" if b else "",
    ]
    return {"final_summary": "\n".join(line for line in summary_lines if line)}
