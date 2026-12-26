from langgraph.types import Send

from vacation_planner.state import TripState


def stage1_fanout(state: TripState) -> list[Send]:
    """Launch Stage 1 nodes in parallel based on planning_order."""
    order = state.get("planning_order", "transport_first")
    if order == "places_first":
        return [Send("places", state)]
    return [
        Send("flight", state),
        Send("train", state),
        Send("bus", state),
    ]


def after_budget_router(state: TripState) -> str:
    """After Stage 1's live budget, pause for review; after Stage 2, summarize."""
    if not state.get("stage1_done", False):
        return "stage1_review"
    return "summary"


def stage2_fanout(state: TripState) -> list[Send]:
    """Launch the remaining Stage 2 nodes in parallel."""
    order = state.get("planning_order", "transport_first")
    if order == "places_first":
        return [
            Send("flight", state),
            Send("train", state),
            Send("bus", state),
            Send("hotel", state),
        ]
    return [
        Send("hotel", state),
        Send("places", state),
    ]