from pydantic import BaseModel, Field


class BudgetBreakdown(BaseModel):
    """Deterministic 5-bucket cost summary computed by pure Python."""

    main_transit: float = Field(ge=0)
    stay: float = Field(ge=0)
    local_transit: float = Field(ge=0)
    activities: float = Field(ge=0)
    food_and_misc: float = Field(ge=0)
    total_cost: float = Field(ge=0)
    user_budget: float = Field(ge=0)
    is_over_budget: bool
    difference: float
