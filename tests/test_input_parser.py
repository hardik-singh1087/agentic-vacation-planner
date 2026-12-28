from unittest.mock import MagicMock, patch

import pytest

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
from vacation_planner.utils.input_parser import (
    fuzzy_match,
    parse_entry_reply,
    parse_places_review,
    parse_transport_review,
)


def _mock_llm_returning(return_obj):
    """Build a mock get_llm() whose with_structured_output().invoke() returns return_obj."""
    mock_structured = MagicMock()
    mock_structured.invoke.return_value = return_obj
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = mock_structured
    return mock_llm


# ---------------------------------------------------------------------------
# fuzzy_match
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "raw, choices, expected",
    [
        ("places_first", PLANNING_ORDERS, "places_first"),
        ("plaaces first", PLANNING_ORDERS, "places_first"),
        ("TRANSPORT FIRST", PLANNING_ORDERS, "transport_first"),
        ("fasted", TRAIN_PRIORITIES, "fastest"),
        ("cheepest", TRAIN_PRIORITIES, "cheapest"),
        ("3e", TRAIN_TIERS, "3E"),
        ("3a", TRAIN_TIERS, "3A"),
        ("trane", TRANSPORT_MODES, "train"),
        ("flicht", TRANSPORT_MODES, "flight"),
    ],
)
def test_fuzzy_match_handles_exact_casing_and_typos(raw, choices, expected):
    assert fuzzy_match(raw, choices) == expected


@pytest.mark.parametrize("raw", [None, "", "   ", "xyzqwerty"])
def test_fuzzy_match_returns_none_for_empty_or_unrecognized(raw):
    assert fuzzy_match(raw, TRANSPORT_MODES) is None


# ---------------------------------------------------------------------------
# parse_entry_reply
# ---------------------------------------------------------------------------


@patch("vacation_planner.utils.input_parser.get_llm")
def test_parse_entry_reply_places_first_skips_llm_and_prefs(mock_get_llm):
    order, prefs = parse_entry_reply({"planning_order": "plaaces first"})

    assert order == "places_first"
    assert prefs is None
    mock_get_llm.assert_not_called()


@patch("vacation_planner.utils.input_parser.get_llm")
def test_parse_entry_reply_transport_first_fast_path(mock_get_llm):
    order, prefs = parse_entry_reply(
        {
            "planning_order": "transport_first",
            "train_priority": "fasted",
            "train_tier": "3e",
        }
    )

    assert order == "transport_first"
    assert prefs is not None
    assert prefs.priority == "fastest"
    assert prefs.tier == "3E"
    mock_get_llm.assert_not_called()


@patch("vacation_planner.utils.input_parser.get_llm")
def test_parse_entry_reply_falls_back_to_llm_for_free_text(mock_get_llm):
    mock_get_llm.side_effect = [
        _mock_llm_returning(PlanningOrderChoice(planning_order="transport_first")),
        _mock_llm_returning(
            TransportPreferencesInput(train_priority="cheapest", train_tier="SL")
        ),
    ]

    order, prefs = parse_entry_reply("take the cheapest sleeper train option")

    assert order == "transport_first"
    assert prefs is not None
    assert prefs.priority == "cheapest"
    assert prefs.tier == "SL"
    assert mock_get_llm.call_count == 2


# ---------------------------------------------------------------------------
# parse_transport_review
# ---------------------------------------------------------------------------


SAMPLE_OPTIONS = [
    {"mode": "bus", "provider": "RSRTC", "fare": 400.0},
    {"mode": "train", "provider": "Jan Shatabdi", "fare": 550.0},
]


@patch("vacation_planner.utils.input_parser.get_llm")
def test_parse_transport_review_skip_returns_none(mock_get_llm):
    assert parse_transport_review({"selected_mode": "skip"}, SAMPLE_OPTIONS) is None
    assert parse_transport_review({"selected_mode": ""}, SAMPLE_OPTIONS) is None
    mock_get_llm.assert_not_called()


@patch("vacation_planner.utils.input_parser.get_llm")
def test_parse_transport_review_fuzzy_match_no_llm(mock_get_llm):
    assert parse_transport_review({"selected_mode": "trane"}, SAMPLE_OPTIONS) == "train"
    mock_get_llm.assert_not_called()


@patch("vacation_planner.utils.input_parser.get_llm")
def test_parse_transport_review_llm_fallback(mock_get_llm):
    mock_get_llm.return_value = _mock_llm_returning(
        TransportReviewSelection(selected_mode="bus")
    )

    result = parse_transport_review(
        {"selected_mode": "pick the cheapest one"}, SAMPLE_OPTIONS
    )

    assert result == "bus"
    mock_get_llm.assert_called_once()


# ---------------------------------------------------------------------------
# parse_places_review
# ---------------------------------------------------------------------------


SAMPLE_STOPS = [{"place_name": "Amer Fort", "time_of_day": "morning", "entry_fee": 200.0}]


@patch("vacation_planner.utils.input_parser.get_llm")
def test_parse_places_review_fast_path_no_llm(mock_get_llm):
    locked_time, locked_area, prefs = parse_places_review(
        {
            "locked_event_time": "17:00",
            "locked_event_area": "JLN Marg",
            "train_priority": "fasted",
            "train_tier": "3e",
        },
        SAMPLE_STOPS,
    )

    assert locked_time == "17:00"
    assert locked_area == "JLN Marg"
    assert prefs.priority == "fastest"
    assert prefs.tier == "3E"
    mock_get_llm.assert_not_called()


@patch("vacation_planner.utils.input_parser.get_llm")
def test_parse_places_review_skips_no_llm(mock_get_llm):
    locked_time, locked_area, prefs = parse_places_review(
        {
            "locked_event_time": "s",
            "locked_event_area": "skip",
            "train_priority": "balanced",
            "train_tier": "3A",
        },
        SAMPLE_STOPS,
    )

    assert locked_time is None
    assert locked_area is None
    assert prefs.priority == "balanced"
    assert prefs.tier == "3A"
    mock_get_llm.assert_not_called()


@patch("vacation_planner.utils.input_parser.get_llm")
def test_parse_places_review_falls_back_to_llm_for_natural_time(mock_get_llm):
    mock_get_llm.return_value = _mock_llm_returning(
        PlacesReviewSelection(
            locked_event_time="17:00",
            locked_event_area="JLN Marg",
            train_priority="cheapest",
            train_tier="SL",
        )
    )

    locked_time, locked_area, prefs = parse_places_review(
        {
            "locked_event_time": "by 5 pm in the evening",
            "locked_event_area": "near JLN Marg",
            "train_priority": "cheapest",
            "train_tier": "SL",
        },
        SAMPLE_STOPS,
    )

    assert locked_time == "17:00"
    assert locked_area == "near JLN Marg"
    assert prefs.priority == "cheapest"
    assert prefs.tier == "SL"
    mock_get_llm.assert_called_once()
