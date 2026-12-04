"""Tests for validator_node checks, max-2-retry cap, and validation_warnings emission."""

from app.graph.nodes.validator import validator_node
from app.graph.state import (
    ActivityStop,
    AttractionCandidate,
    BudgetBreakdown,
    DayPlan,
    TripPreferences,
    TripStop,
)


async def test_validator_catches_closure_distance_and_budget():
    prefs = TripPreferences(budget_amount=1000, budget_currency="USD")
    stops = [TripStop(stop_index=0, city="Paris", arrival_date="2027-05-03", departure_date="2027-05-04", nights=1)]
    attractions = {
        0: [AttractionCandidate(name="Louvre Museum", closed_weekdays=["Tuesday"], lat=48.8606, lon=2.3376)]
    }
    itinerary = [
        DayPlan(
            day_number=1,
            date="2027-05-04",
            weekday="Tuesday",
            stop_city="Paris",
            stops=[
                ActivityStop(time_slot="Morning", title="Louvre Museum", lat=48.8606, lon=2.3376),
                # ~70 km away to trigger intra-city transit check
                ActivityStop(time_slot="Afternoon", title="Far Suburb", lat=49.45, lon=2.10),
            ],
        )
    ]
    budget = BudgetBreakdown(currency="USD", grand_total=1500.0, within_budget=False)

    first = await validator_node(
        {
            "preferences": prefs,
            "stops": stops,
            "attractions_by_stop": attractions,
            "itinerary": itinerary,
            "budget": budget,
            "validation_attempts": 0,
        }
    )
    assert first["validation_attempts"] == 1
    assert len(first["validation_issues"]) == 3
    assert first["validation_warnings"] == []

    second = await validator_node(
        {
            "preferences": prefs,
            "stops": stops,
            "attractions_by_stop": attractions,
            "itinerary": itinerary,
            "budget": budget,
            "validation_attempts": 1,
        }
    )
    assert second["validation_attempts"] == 2
    assert second["validation_issues"] == []
    assert len(second["validation_warnings"]) == 3
