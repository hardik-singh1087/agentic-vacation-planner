import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from vacation_planner.nodes import (
    budget_node,
    bus_node,
    flight_node,
    hotel_node,
    places_node,
    summary_node,
    train_node,
)
from vacation_planner.state import TripState


def fanout_research(state: TripState) -> list[Send]:
    """Dispatch all 5 independent research branches in parallel."""
    return [
        Send("flight", state),
        Send("train", state),
        Send("bus", state),
        Send("hotel", state),
        Send("places", state),
    ]


def build_graph(db_path: str = "trips.db"):
    """Construct and compile the LangGraph workflow with SQLite checkpointing."""
    builder = StateGraph(TripState)

    # 1. Register all nodes
    builder.add_node("flight", flight_node)
    builder.add_node("train", train_node)
    builder.add_node("bus", bus_node)
    builder.add_node("hotel", hotel_node)
    builder.add_node("places", places_node)
    builder.add_node("budget", budget_node)
    builder.add_node("summary", summary_node)

    # 2. Fan out from START into all 5 research nodes in parallel
    builder.add_conditional_edges(
        START,
        fanout_research,
        ["flight", "train", "bus", "hotel", "places"],
    )

    # 3. Fan in: every research node feeds into the deterministic budget node
    for node_name in ["flight", "train", "bus", "hotel", "places"]:
        builder.add_edge(node_name, "budget")

    # 4. Sequential finish: budget -> summary -> END
    builder.add_edge("budget", "summary")
    builder.add_edge("summary", END)

    # 5. Local persistence using SqliteSaver
    conn = sqlite3.connect(db_path, check_same_thread=False)
    checkpointer = SqliteSaver(conn)

    return builder.compile(checkpointer=checkpointer)
