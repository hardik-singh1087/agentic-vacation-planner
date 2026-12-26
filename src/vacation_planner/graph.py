import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

from vacation_planner.nodes import (
    budget_node,
    bus_node,
    entry_gate_node,
    flight_node,
    hotel_node,
    places_node,
    stage1_review_node,
    summary_node,
    train_node,
)
from vacation_planner.routing import (
    after_budget_router,
    stage1_fanout,
    stage2_fanout,
)
from vacation_planner.state import TripState


def build_graph(db_path: str = "trips.db"):
    builder = StateGraph(TripState)

    # Gates (pure interrupt nodes)
    builder.add_node("entry_gate", entry_gate_node)
    builder.add_node("stage1_review", stage1_review_node)

    # Research nodes
    builder.add_node("flight", flight_node)
    builder.add_node("train", train_node)
    builder.add_node("bus", bus_node)
    builder.add_node("hotel", hotel_node)
    builder.add_node("places", places_node)

    # Synthesis nodes
    builder.add_node("budget", budget_node)
    builder.add_node("summary", summary_node)

    # Flow: START -> entry_gate -> Stage 1 fan-out -> budget -> (stage1_review | summary)
    builder.add_edge(START, "entry_gate")
    builder.add_conditional_edges(
        "entry_gate",
        stage1_fanout,
        ["flight", "train", "bus", "places"],
    )

    for node_name in ("flight", "train", "bus", "hotel", "places"):
        builder.add_edge(node_name, "budget")

    builder.add_conditional_edges(
        "budget",
        after_budget_router,
        {"stage1_review": "stage1_review", "summary": "summary"},
    )

    builder.add_conditional_edges(
        "stage1_review",
        stage2_fanout,
        ["flight", "train", "bus", "hotel", "places"],
    )

    builder.add_edge("summary", END)

    conn = sqlite3.connect(db_path, check_same_thread=False)
    checkpointer = SqliteSaver(conn)
    return builder.compile(checkpointer=checkpointer)