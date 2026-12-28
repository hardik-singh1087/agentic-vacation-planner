import re

from rapidfuzz import fuzz, process

from vacation_planner.llm import get_llm
from vacation_planner.schemas.gates import (
    PLANNING_ORDERS,
    TRAIN_PRIORITIES,
    TRAIN_TIERS,
    TRANSPORT_MODES,
    PlacesReviewSelection,
    PlanningOrderChoice,
    TransportPreferencesInput,
    TransportReviewSelection,
)
from vacation_planner.schemas.transport import TrainPreferences

SKIP_TOKENS = {"s", "skip", "none", "no", "na", "n/a", ""}
DEFAULT_THRESHOLD = 70
TIME_24H_RE = re.compile(r"^\d{1,2}:\d{2}$")


def fuzzy_match(
    raw: str | None,
    choices: list[str],
    threshold: int = DEFAULT_THRESHOLD,
) -> str | None:
    """Return the closest choice if confidence >= threshold, else None."""
    if not raw or not raw.strip():
        return None

    cleaned = raw.strip().lower().replace("_", " ")
    for choice in choices:
        if cleaned == choice.lower().replace("_", " "):
            return choice

    normalized = [c.lower().replace("_", " ") for c in choices]
    result = process.extractOne(cleaned, normalized, scorer=fuzz.WRatio)
    if result and result[1] >= threshold:
        return choices[result[2]]
    return None


def is_skip(raw: str | None) -> bool:
    return raw is None or raw.strip().lower() in SKIP_TOKENS


def parse_entry_reply(user_reply: dict | str) -> tuple[str, TrainPreferences | None]:
    """Parse entry_gate input into (planning_order, optional TrainPreferences)."""
    if isinstance(user_reply, dict):
        raw_order = user_reply.get("planning_order", "")
        raw_priority = user_reply.get("train_priority", "")
        raw_tier = user_reply.get("train_tier", "")
    else:
        raw_order, raw_priority, raw_tier = str(user_reply), "", ""

    order = fuzzy_match(raw_order, PLANNING_ORDERS)
    if order is None:
        order = (
            get_llm()
            .with_structured_output(PlanningOrderChoice)
            .invoke(
                "Determine whether the user wants 'transport_first' or 'places_first'. "
                "Default to 'transport_first' if unclear.\n\n"
                f"User input: {user_reply}"
            )
            .planning_order
        )

    if order != "transport_first":
        return order, None

    priority = fuzzy_match(raw_priority, TRAIN_PRIORITIES)
    tier = fuzzy_match(raw_tier, TRAIN_TIERS)

    if priority is None or tier is None:
        parsed = (
            get_llm()
            .with_structured_output(TransportPreferencesInput)
            .invoke(
                "Normalize the user's transport preferences into the exact schema fields. "
                "Use defaults for missing or unclear fields.\n\n"
                f"User input: {user_reply}"
            )
        )
        priority = priority or parsed.train_priority
        tier = tier or parsed.train_tier

    return order, TrainPreferences(priority=priority, tier=tier)


def parse_transport_review(user_reply: dict | str, options: list[dict]) -> str | None:
    """Parse the user's selected transport mode from Stage 1 review."""
    raw_mode = (
        user_reply.get("selected_mode", "")
        if isinstance(user_reply, dict)
        else str(user_reply)
    )
    if is_skip(raw_mode):
        return None

    selected_mode = fuzzy_match(raw_mode, TRANSPORT_MODES)
    if selected_mode is not None:
        return selected_mode

    return (
        get_llm()
        .with_structured_output(TransportReviewSelection)
        .invoke(
            "Determine which transport mode the user wants to lock in from these options.\n"
            f"Available options: {options}\n"
            f"User input: {user_reply}"
        )
        .selected_mode
    )


def parse_places_review(
    user_reply: dict | str,
    stops: list[dict],
) -> tuple[str | None, str | None, TrainPreferences]:
    """Parse timing, venue area, and Stage 2 train preferences from places_first review."""
    if isinstance(user_reply, dict):
        raw_time = user_reply.get("locked_event_time")
        raw_area = user_reply.get("locked_event_area")
        raw_priority = user_reply.get("train_priority", "")
        raw_tier = user_reply.get("train_tier", "")
    else:
        raw_time, raw_area, raw_priority, raw_tier = None, None, "", ""

    time_is_clear = is_skip(raw_time) or bool(TIME_24H_RE.match((raw_time or "").strip()))
    area_is_clear = is_skip(raw_area) or len((raw_area or "").strip().split()) <= 4

    priority = fuzzy_match(raw_priority, TRAIN_PRIORITIES)
    tier = fuzzy_match(raw_tier, TRAIN_TIERS)

    if time_is_clear and area_is_clear and priority is not None and tier is not None:
        locked_time = None if is_skip(raw_time) else raw_time.strip()
        locked_area = None if is_skip(raw_area) else raw_area.strip()
        return locked_time, locked_area, TrainPreferences(priority=priority, tier=tier)

    parsed = (
        get_llm()
        .with_structured_output(PlacesReviewSelection)
        .invoke(
            "Extract event timing (24h HH:MM or null), venue area (or null), "
            "train priority, and train tier. Use defaults if missing.\n\n"
            f"Places/events found: {stops}\n"
            f"User input: {user_reply}"
        )
    )
    locked_time = None if is_skip(raw_time) else (raw_time.strip() if time_is_clear else parsed.locked_event_time)
    locked_area = None if is_skip(raw_area) else (raw_area.strip() if area_is_clear else parsed.locked_event_area)
    return (
        locked_time,
        locked_area,
        TrainPreferences(
            priority=priority or parsed.train_priority,
            tier=tier or parsed.train_tier,
        ),
    )
