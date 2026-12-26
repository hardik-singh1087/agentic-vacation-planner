from typing import Optional

from vacation_planner.schemas import BudgetBreakdown, DayStop, HotelOption, TransportOption

# Default daily allowances in INR
DEFAULT_DAILY_LOCAL_TRANSIT = 400.0
DEFAULT_DAILY_FOOD_AND_MISC = 700.0


def calculate_budget(
    selected_transport: Optional[TransportOption],
    selected_hotel: Optional[HotelOption],
    day_stops: list[DayStop],
    num_days: int,
    user_budget: float,
    daily_local_transit: float = DEFAULT_DAILY_LOCAL_TRANSIT,
    daily_food_and_misc: float = DEFAULT_DAILY_FOOD_AND_MISC,
) -> BudgetBreakdown:
    """Calculate the 5-bucket trip cost deterministically in INR."""

    # Bucket 1: Main Transit (round-trip)
    main_transit = selected_transport.estimated_fare if selected_transport else 0.0

    # Bucket 2: Stay
    stay = (
        selected_hotel.price_per_night * selected_hotel.nights
        if selected_hotel
        else 0.0
    )

    # Bucket 3: Local Transit
    local_transit = daily_local_transit * num_days

    # Bucket 4: Activities & Entry Fees (sum of all planned stops)
    activities = sum(stop.entry_fee for stop in day_stops)

    # Bucket 5: Food & Misc Buffer
    food_and_misc = daily_food_and_misc * num_days

    # Total & comparison against user's budget
    total_cost = round(
        main_transit + stay + local_transit + activities + food_and_misc, 2
    )
    difference = round(user_budget - total_cost, 2)
    is_over_budget = total_cost > user_budget

    return BudgetBreakdown(
        main_transit=round(main_transit, 2),
        stay=round(stay, 2),
        local_transit=round(local_transit, 2),
        activities=round(activities, 2),
        food_and_misc=round(food_and_misc, 2),
        total_cost=total_cost,
        user_budget=round(user_budget, 2),
        is_over_budget=is_over_budget,
        difference=difference,
    )
