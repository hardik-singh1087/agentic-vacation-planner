import os
from typing import List

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

from src.budget import calculate_budget
from src.schemas import DayStop, HotelOption, TransportOption
from src.state import TripState
from src.tools import (
    build_bus_search_links,
    build_google_flights_url,
    search_web,
)

load_dotenv()


# Small wrapper models so Gemini can return lists cleanly via structured output
class HotelListOutput(BaseModel):
    hotels: List[HotelOption] = Field(..., min_length=1, max_length=2)


class DayStopListOutput(BaseModel):
    stops: List[DayStop] = Field(..., min_length=1)


def get_llm() -> ChatGoogleGenerativeAI:
    """Lazily initialize Gemini chat model using GOOGLE_API_KEY from .env."""
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    return ChatGoogleGenerativeAI(model=model_name, temperature=0)


# --- 1. Parallel Transport Nodes ---

def flight_node(state: TripState) -> dict:
    """Search flight fares, extract a TransportOption, and attach a Google Flights link."""
    try:
        query = (
            f"{state['origin']} to {state['destination']} one way flight price INR "
            f"{state['start_date']}"
        )
        raw = search_web(query, max_results=3)
        llm = get_llm().with_structured_output(TransportOption)
        option = llm.invoke(
            f"Extract the cheapest realistic flight option in INR from these results:\n\n{raw}\n\n"
            "Set mode='flight'. If exact duration isn't stated, give a realistic flight duration in hours."
        )
        # Always override URL deterministically so the LLM never hallucinates a link
        option.booking_url = build_google_flights_url(
            state["origin"], state["destination"], state["start_date"]
        )
        option.booking_site = "Google Flights"
        return {"transport_options": [option]}
    except Exception as e:
        return {"errors": [f"flight_node failed: {e}"]}


def train_node(state: TripState) -> dict:
    """Search train options/fares and build a TransportOption for manual IRCTC booking."""
    try:
        query = (
            f"{state['origin']} to {state['destination']} train 3AC fare IRCTC duration"
        )
        raw = search_web(query, max_results=3)
        llm = get_llm().with_structured_output(TransportOption)
        option = llm.invoke(
            f"Extract the best practical train option (prefer 3AC or Express) in INR from these results:\n\n{raw}\n\n"
            "Set mode='train', booking_site='IRCTC', and put train number/class/station details in notes."
        )
        option.booking_url = "https://www.irctc.co.in/nget/train-search"
        return {"transport_options": [option]}
    except Exception as e:
        return {"errors": [f"train_node failed: {e}"]}


def bus_node(state: TripState) -> dict:
    """Search bus options/fares and attach deterministic redBus/AbhiBus links."""
    try:
        query = (
            f"{state['origin']} to {state['destination']} AC sleeper bus ticket price INR duration"
        )
        raw = search_web(query, max_results=3)
        llm = get_llm().with_structured_output(TransportOption)
        option = llm.invoke(
            f"Extract the cheapest practical AC bus option in INR from these results:\n\n{raw}\n\n"
            "Set mode='bus' and mention bus type (e.g., AC Sleeper/Volvo) in notes."
        )
        bus_links = build_bus_search_links(state["origin"], state["destination"])
        option.booking_url = bus_links["redBus"]
        option.booking_site = "redBus"
        return {"transport_options": [option]}
    except Exception as e:
        return {"errors": [f"bus_node failed: {e}"]}


# --- 2. Parallel Stay & Places Nodes ---

def hotel_node(state: TripState) -> dict:
    """Search budget/mid-range hotels in the destination."""
    try:
        nights = max(1, state["num_days"] - 1)
        query = f"best budget mid range hotels in {state['destination']} price per night INR"
        raw = search_web(query, max_results=3)
        llm = get_llm().with_structured_output(HotelListOutput)
        result = llm.invoke(
            f"Extract 1 to 2 realistic hotel options in INR from these results:\n\n{raw}\n\n"
            f"Set nights={nights} for each option."
        )
        return {"hotel_options": result.hotels}
    except Exception as e:
        return {"errors": [f"hotel_node failed: {e}"]}


def places_node(state: TripState) -> dict:
    """Build day stops either from user-provided places (BYOI) or auto-suggest."""
    try:
        if state.get("user_places"):
            places_hint = ", ".join(state["user_places"])
            query = f"{state['destination']} entry fee timings for {places_hint}"
            instruction = (
                f"Organize these user-requested places into a realistic {state['num_days']}-day plan "
                f"(morning/afternoon/evening): {places_hint}."
            )
        else:
            query = f"top places to visit in {state['destination']} entry fee INR"
            instruction = (
                f"Suggest a realistic {state['num_days']}-day itinerary "
                f"(morning/afternoon/evening stops) for {state['destination']}."
            )

        raw = search_web(query, max_results=4)
        llm = get_llm().with_structured_output(DayStopListOutput)
        result = llm.invoke(
            f"{instruction}\n\nUse these search results for accurate entry fees in INR:\n\n{raw}"
        )
        return {"day_stops": result.stops}
    except Exception as e:
        return {"errors": [f"places_node failed: {e}"]}


# --- 3. Merge, Deterministic Math & Summary Nodes ---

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
        f"Trip Plan: {state['origin']} → {state['destination']} ({state['num_days']} days)",
        f"Recommended Transport: {t.mode.upper()} — {t.provider} (₹{t.estimated_fare:,.0f})" if t else "Recommended Transport: N/A",
        f"Recommended Stay: {h.name}, {h.area} (₹{h.price_per_night:,.0f}/night × {h.nights} nights)" if h else "Recommended Stay: N/A",
        f"Total Estimated Cost: ₹{b.total_cost:,.0f} vs Budget ₹{b.user_budget:,.0f} ({status} by ₹{diff:,.0f})" if b else "",
    ]
    return {"final_summary": "\n".join(line for line in summary_lines if line)}
