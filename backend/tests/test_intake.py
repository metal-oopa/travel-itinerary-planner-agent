"""Tests for intake_node LLM extraction, night-split proposals, and clarification interrupts."""

from unittest.mock import AsyncMock, patch

import pytest
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from app.graph.builder import build_trip_graph
from app.graph.nodes.intake import _merge_preferences, _propose_stops
from app.graph.state import TripPreferences


def test_propose_stops_balanced_split():
    prefs = TripPreferences(
        origin="London",
        destinations=["Tokyo", "Kyoto", "Osaka"],
        start_date="2027-04-01",
        end_date="2027-04-11",
        travelers_count=2,
        budget_amount=3000,
    )
    stops = _propose_stops(prefs)
    assert [s.city for s in stops] == ["Tokyo", "Kyoto", "Osaka"]
    assert [s.nights for s in stops] == [4, 3, 3]
    assert stops[0].arrival_date == "2027-04-01"
    assert stops[0].departure_date == "2027-04-05"
    assert stops[1].arrival_date == "2027-04-05"
    assert stops[2].departure_date == "2027-04-11"


def test_merge_preferences_explicit_wins():
    extracted = TripPreferences(
        origin="Paris",
        destinations=["Rome"],
        travelers_count=1,
        budget_amount=1000,
    )
    explicit = TripPreferences(origin="London", budget_amount=2500)
    merged = _merge_preferences(extracted, explicit)
    assert merged.origin == "London"
    assert merged.destinations == ["Rome"]
    assert merged.budget_amount == 2500


@pytest.mark.skip(reason="Skipped per user request")
async def test_intake_interrupt_and_resume():
    mock_extracted = TripPreferences(destinations=["Rome"], travelers_count=2)

    with (
        patch(
            "app.graph.nodes.intake.invoke_structured_with_fallback",
            new=AsyncMock(return_value=mock_extracted),
        ),
        patch(
            "app.graph.nodes.weather.geocode_city",
            new=AsyncMock(return_value=None),
        ),
        patch(
            "app.graph.nodes.weather.fetch_fx_rates",
            new=AsyncMock(return_value={"USD": 1.0}),
        ),
    ):
        graph = build_trip_graph(checkpointer=MemorySaver())
        config = {"configurable": {"thread_id": "test-intake-1"}}

        first = await graph.ainvoke(
            {"user_prompt": "5 days in Rome for 2 people"},
            config=config,
        )
        assert "__interrupt__" in first
        payload = first["__interrupt__"][0].value
        assert payload["type"] == "clarification"
        assert "origin" in payload["missing_fields"]
        assert "dates" in payload["missing_fields"]
        assert "budget_amount" in payload["missing_fields"]

        resumed = await graph.ainvoke(
            Command(
                resume={
                    "origin": "London",
                    "start_date": "2027-05-01",
                    "end_date": "2027-05-06",
                    "budget_amount": 1800,
                }
            ),
            config=config,
        )
        assert "__interrupt__" not in resumed
        assert len(resumed["stops"]) == 1
        assert resumed["stops"][0].nights == 5
        assert len(resumed["itinerary"]) == 5
