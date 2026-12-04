"""End-to-end StateGraph flow tests with mocked external APIs and LLM calls."""

from unittest.mock import AsyncMock, patch

from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from app.graph.builder import build_trip_graph
from app.graph.state import (
    AlternativeDateWindow,
    GeoPoint,
    TripPreferences,
    WeatherAssessment,
    WeatherDay,
)


def _mock_external_deps(weather_fn):
    return (
        patch(
            "app.graph.nodes.weather.geocode_city",
            new=AsyncMock(
                return_value=GeoPoint(
                    city="Tokyo",
                    lat=35.6762,
                    lon=139.6503,
                    country="Japan",
                    currency="JPY",
                    timezone="Asia/Tokyo",
                )
            ),
        ),
        patch("app.graph.nodes.weather.fetch_stop_weather", side_effect=weather_fn),
        patch("app.graph.nodes.weather.fetch_fx_rates", new=AsyncMock(return_value={"USD": 1.0, "JPY": 150.0})),
        patch("app.graph.nodes.transport.search_serpapi_flights", new=AsyncMock(return_value=[])),
        patch("app.graph.nodes.transport.search_transport_snippets", new=AsyncMock(return_value=[])),
        patch("app.graph.nodes.transport.invoke_structured_with_fallback", new=AsyncMock(side_effect=RuntimeError("skip"))),
        patch("app.graph.nodes.stays.search_serpapi_hotels", new=AsyncMock(return_value=[])),
        patch("app.graph.nodes.stays.search_neighborhood_stays", new=AsyncMock(return_value=[])),
        patch("app.graph.nodes.stays.invoke_structured_with_fallback", new=AsyncMock(side_effect=RuntimeError("skip"))),
        patch("app.graph.nodes.attractions.fetch_city_pois", new=AsyncMock(return_value=[])),
        patch("app.graph.nodes.attractions.web_search", new=AsyncMock(return_value=[])),
        patch("app.graph.nodes.attractions.invoke_structured_with_fallback", new=AsyncMock(side_effect=RuntimeError("skip"))),
        patch("app.graph.nodes.logistics.search_destination_logistics", new=AsyncMock(return_value=[])),
        patch("app.graph.nodes.logistics.web_search", new=AsyncMock(return_value=[])),
        patch("app.graph.nodes.logistics.invoke_structured_with_fallback", new=AsyncMock(side_effect=RuntimeError("skip"))),
        patch("app.graph.nodes.itinerary.invoke_structured_with_fallback", new=AsyncMock(side_effect=RuntimeError("skip"))),
        patch("app.graph.nodes.router.invoke_structured_with_fallback", new=AsyncMock(side_effect=RuntimeError("skip"))),
    )


async def test_bad_weather_switch_dates_path():
    async def weather_fn(_geo, arr, _dep):
        if arr == "2027-04-01":
            return WeatherAssessment(
                source="archive",
                severity="bad",
                summary="Heavy rain",
                days=[WeatherDay(date=arr, precipitation_mm=25.0)],
            )
        return WeatherAssessment(
            source="archive",
            severity="good",
            summary="Clear skies",
            days=[WeatherDay(date=arr, precipitation_mm=0.0)],
        )

    alt = [AlternativeDateWindow(start_date="2027-04-08", end_date="2027-04-11", score=1.0, weather_summary="Good")]
    patches = _mock_external_deps(weather_fn)
    with (
        patches[0], patches[1], patches[2], patches[3], patches[4], patches[5],
        patches[6], patches[7], patches[8], patches[9], patches[10], patches[11],
        patches[12], patches[13], patches[14], patches[15], patches[16],
        patch("app.graph.nodes.weather.find_alternative_windows", new=AsyncMock(return_value=alt)),
    ):
        graph = build_trip_graph(checkpointer=MemorySaver())
        config = {"configurable": {"thread_id": "flow-switch-1"}}
        prefs = TripPreferences(
            origin="London",
            destinations=["Tokyo"],
            start_date="2027-04-01",
            end_date="2027-04-04",
            travelers_count=2,
            budget_amount=2500,
        )
        paused = await graph.ainvoke({"preferences": prefs}, config=config)
        assert "__interrupt__" in paused
        assert paused["__interrupt__"][0].value["type"] == "weather_advisory"

        resumed = await graph.ainvoke(
            Command(resume={"action": "switch_dates", "start_date": "2027-04-08", "end_date": "2027-04-11"}),
            config=config,
        )
        assert "__interrupt__" not in resumed
        assert resumed["preferences"].start_date == "2027-04-08"
        assert resumed["stops"][0].arrival_date == "2027-04-08"
        assert len(resumed["itinerary"]) == 3


async def test_bad_weather_proceed_anyway_and_refinement():
    async def bad_weather(_geo, arr, _dep):
        return WeatherAssessment(
            source="archive",
            severity="bad",
            summary="Stormy",
            days=[WeatherDay(date=arr, precipitation_mm=30.0)],
        )

    alt = [AlternativeDateWindow(start_date="2027-04-08", end_date="2027-04-10", score=0.9, weather_summary="Good")]
    patches = _mock_external_deps(bad_weather)
    with (
        patches[0], patches[1], patches[2], patches[3], patches[4], patches[5],
        patches[6], patches[7], patches[8], patches[9], patches[10], patches[11],
        patches[12], patches[13], patches[14], patches[15], patches[16],
        patch("app.graph.nodes.weather.find_alternative_windows", new=AsyncMock(return_value=alt)),
    ):
        graph = build_trip_graph(checkpointer=MemorySaver())
        config = {"configurable": {"thread_id": "flow-proceed-1"}}
        prefs = TripPreferences(
            origin="London",
            destinations=["Tokyo"],
            start_date="2027-04-01",
            end_date="2027-04-03",
            travelers_count=2,
            budget_amount=2500,
        )
        paused = await graph.ainvoke({"preferences": prefs}, config=config)
        assert "__interrupt__" in paused

        resumed = await graph.ainvoke(Command(resume={"action": "proceed_anyway"}), config=config)
        assert "__interrupt__" not in resumed
        assert resumed["weather_overview"].weather_decision == "approved_anyway"
        packing = [p.item.lower() for p in resumed["trip_logistics"].packing_checklist]
        assert any("rain" in item for item in packing)

        refined = await graph.ainvoke(
            {"refinement_instruction": "Swap Day 2 afternoon for a street food market"},
            config=config,
        )
        assert refined["active_refinement_target"] == "itinerary"
        assert len(refined["itinerary"]) == 2
