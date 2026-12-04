"""Tests for conversational refinement router classification."""

from unittest.mock import AsyncMock, patch

from app.graph.nodes.router import router_node
from app.graph.state import DayPlan


async def test_router_new_trip_when_no_itinerary():
    res = await router_node({"user_prompt": "5 days in Rome"})
    assert res["active_refinement_target"] == "new_trip"


async def test_router_keyword_fallback_targets():
    existing = [DayPlan(day_number=1, date="2027-05-01", weekday="Saturday", stop_city="Rome")]
    with patch(
        "app.graph.nodes.router.invoke_structured_with_fallback",
        new=AsyncMock(side_effect=RuntimeError("no key")),
    ):
        r1 = await router_node({"itinerary": existing, "refinement_instruction": "Prefer train instead of flight"})
        assert r1["active_refinement_target"] == "transport"

        r2 = await router_node({"itinerary": existing, "refinement_instruction": "Find a cheaper airbnb"})
        assert r2["active_refinement_target"] == "stays"

        r3 = await router_node({"itinerary": existing, "refinement_instruction": "Swap Day 2 afternoon for street food"})
        assert r3["active_refinement_target"] == "itinerary"

        r4 = await router_node({"itinerary": existing, "refinement_instruction": "Shift dates by one week"})
        assert r4["active_refinement_target"] == "weather"

        r5 = await router_node({"itinerary": existing, "refinement_instruction": "Add Florence as a second city"})
        assert r5["active_refinement_target"] == "intake"
