from vacation_planner.graph import build_graph


def main():
    graph = build_graph(db_path="trips.db")

    initial_state = {
        "origin": "Kota",
        "destination": "Jaipur",
        "start_date": "2027-01-10",
        "num_days": 3,
        "user_budget": 10000.0,
        "mode_preference": "auto",
        "user_places": ["Amer Fort", "Hawa Mahal"],
        "transport_options": [],
        "hotel_options": [],
        "day_stops": [],
        "selected_transport": None,
        "selected_hotel": None,
        "budget_breakdown": None,
        "final_summary": "",
        "errors": [],
    }

    config = {"configurable": {"thread_id": "cli-test-1"}}

    print("Running vacation planner graph...\n")
    for chunk in graph.stream(initial_state, config=config, stream_mode="updates"):
        for node_name, update in chunk.items():
            print(f"[{node_name}] updated -> keys: {list(update.keys())}")
            if "errors" in update and update["errors"]:
                print(f"  WARNING: {update['errors']}")
            if node_name == "summary":
                print("\n" + "=" * 50)
                print(update.get("final_summary", ""))
                print("=" * 50)

    # Read back the final saved state from SQLite checkpoint
    final_state = graph.get_state(config).values
    print("\n--- Transport Options Found ---")
    for t in final_state.get("transport_options", []):
        print(f"  {t.mode.upper()}: {t.provider} | ₹{t.estimated_fare:,.0f} | {t.booking_url}")

    print("\n--- 5-Bucket Budget ---")
    b = final_state.get("budget_breakdown")
    if b:
        print(b.model_dump())


if __name__ == "__main__":
    main()
