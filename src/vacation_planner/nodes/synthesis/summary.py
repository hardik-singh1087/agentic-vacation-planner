from vacation_planner.state import TripState


def summary_node(state: TripState) -> dict:
    """Format a concise text summary from the computed budget and selections."""
    t = state.get("selected_transport")
    h = state.get("selected_hotel")
    b = state.get("budget_breakdown")

    transport_line = (
        f"{t.mode.upper()} — {t.provider} (INR {t.estimated_fare:,.0f})"
        if t
        else "N/A"
    )
    stay_line = (
        f"{h.name}, {h.area} (INR {h.price_per_night:,.0f}/night x {h.nights} nights)"
        if h
        else "N/A"
    )

    if b:
        status = "UNDER BUDGET" if not b.is_over_budget else "OVER BUDGET"
        budget_line = (
            f"Total Estimated Cost: INR {b.total_cost:,.0f} "
            f"vs Budget INR {b.user_budget:,.0f} ({status} by INR {abs(b.difference):,.0f})"
        )
    else:
        budget_line = "Budget breakdown unavailable."

    summary = (
        f"Trip Plan: {state['origin']} -> {state['destination']} ({state['num_days']} days)\n"
        f"Recommended Transport: {transport_line}\n"
        f"Recommended Stay: {stay_line}\n"
        f"{budget_line}"
    )
    return {"final_summary": summary}
