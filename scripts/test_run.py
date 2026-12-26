import uuid
from langgraph.types import Command

from vacation_planner.graph import build_graph


def prompt_entry_gate(payload: dict) -> dict:
    """Collect planning order and upfront train preferences."""
    print("\n" + payload["question"])
    order = (
        input("Planning order (transport_first / places_first) [transport_first]: ")
        .strip()
        or "transport_first"
    )
    priority = (
        input("Train priority (fastest / cheapest / balanced) [balanced]: ")
        .strip()
        or "balanced"
    )
    tier = (
        input("Train tier (2S / SL / 3E / 3A / 2A / 1A / CC / EC / any) [3A]: ")
        .strip()
        or "3A"
    )
    return {
        "planning_order": order,
        "train_priority": priority,
        "train_tier": tier,
    }


def prompt_stage1_review(payload: dict) -> dict:
    """Show Stage 1 options + live budget and let the user lock their choice."""
    print("\n" + payload["question"])

    budget = payload.get("live_budget")
    if budget:
        print(
            f"Live Budget -> Total so far: INR {budget['total_cost']:,.0f} "
            f"/ INR {budget['user_budget']:,.0f}"
        )

    options = payload.get("options", [])
    for idx, opt in enumerate(options, start=1):
        print(f"  {idx}. {opt}")

    # transport_first review
    if any("mode" in opt for opt in options):
        selected_mode = input(
            "Lock transport mode (flight / train / bus, or leave blank for cheapest): "
        ).strip()
        return {"selected_mode": selected_mode or None}

    # places_first review
    locked_time = input(
        "Optional: lock an arrival deadline / event time (e.g., 17:00) [skip]: "
    ).strip()
    locked_area = input(
        "Optional: lock a venue area for nearby hotels (e.g., JLN Marg) [skip]: "
    ).strip()
    return {
        "locked_event_time": locked_time or None,
        "locked_event_area": locked_area or None,
    }


def main():
    graph = build_graph()
    thread_id = f"trip-{uuid.uuid4().hex[:8]}"
    config = {"configurable": {"thread_id": thread_id}}

    initial_state = {
        "origin": "Kota",
        "destination": "Jaipur",
        "start_date": "2027-01-10",
        "num_days": 3,
        "user_budget": 10000.0,
        "transport_options": [],
        "hotel_options": [],
        "day_stops": [],
        "errors": [],
        "stage1_done": False,
    }

    print(f"Starting run with thread_id: {thread_id}")
    result = graph.invoke(initial_state, config=config)

    while "__interrupt__" in result:
        payload = result["__interrupt__"][0].value
        step = payload.get("step")

        if step == "entry_gate":
            resume_value = prompt_entry_gate(payload)
        elif step == "stage1_review":
            resume_value = prompt_stage1_review(payload)
        else:
            print(f"\nUnexpected interrupt payload: {payload}")
            break

        result = graph.invoke(Command(resume=resume_value), config=config)

    print("\n" + "=" * 50)
    print(result.get("final_summary", "No summary generated."))
    print("=" * 50)

    if result.get("errors"):
        print("\nErrors:")
        for err in result["errors"]:
            print(f"  - {err}")


if __name__ == "__main__":
    main()
