import uuid
from langgraph.types import Command

from vacation_planner.graph import build_graph


def prompt_entry_gate(payload: dict) -> dict:
    """Ask planning order first; ask transport prefs immediately only for transport_first."""
    print("\n" + payload["question"])
    order = (
        input("Planning order (transport_first / places_first) [transport_first]: ")
        .strip()
        or "transport_first"
    )

    reply = {"planning_order": order}

    # Only prompt for transport preferences upfront if planning transport_first
    if "place" not in order.lower():
        reply["train_priority"] = (
            input("Train priority (fastest / cheapest / balanced) [balanced]: ").strip()
            or "balanced"
        )
        reply["train_tier"] = (
            input("Train tier (2S / SL / 3E / 3A / 2A / 1A / CC / EC / any) [3A]: ").strip()
            or "3A"
        )

    return reply


def prompt_stage1_review(payload: dict) -> dict:
    """Show Stage 1 options + live budget and collect Stage 2 inputs."""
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

    # places_first review: lock optional timing/area, then ask transport prefs for Stage 2
    locked_time = input(
        "Optional: lock an arrival deadline / event time (e.g., 17:00) [skip]: "
    ).strip()
    locked_area = input(
        "Optional: lock a venue area for nearby hotels (e.g., JLN Marg) [skip]: "
    ).strip()
    train_priority = (
        input("Transport priority (fastest / cheapest / balanced) [balanced]: ").strip()
        or "balanced"
    )
    train_tier = (
        input("If taking a train, preferred tier (2S / SL / 3E / 3A / 2A / 1A / CC / EC / any) [3A]: ").strip()
        or "3A"
    )

    return {
        "locked_event_time": locked_time or None,
        "locked_event_area": locked_area or None,
        "train_priority": train_priority,
        "train_tier": train_tier,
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

