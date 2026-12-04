"""Tests for transport and stays specialist nodes with mocked external tools."""

from unittest.mock import AsyncMock, patch

from app.graph.nodes.stays import stays_node
from app.graph.nodes.transport import transport_node
from app.graph.state import GeoPoint, TripPreferences, TripStop


async def test_transport_node_builds_multi_stop_legs_and_fallback():
    prefs = TripPreferences(
        origin="Paris",
        destinations=["Lyon", "Marseille"],
        round_trip=True,
        start_date="2027-05-01",
        end_date="2027-05-05",
        travelers_count=2,
        budget_currency="EUR",
    )
    origin_geo = GeoPoint(city="Paris", lat=48.8566, lon=2.3522, currency="EUR")
    stops = [
        TripStop(
            stop_index=0,
            city="Lyon",
            arrival_date="2027-05-01",
            departure_date="2027-05-03",
            nights=2,
            geo=GeoPoint(city="Lyon", lat=45.7640, lon=4.8357, currency="EUR"),
        ),
        TripStop(
            stop_index=1,
            city="Marseille",
            arrival_date="2027-05-03",
            departure_date="2027-05-05",
            nights=2,
            geo=GeoPoint(city="Marseille", lat=43.2965, lon=5.3698, currency="EUR"),
        ),
    ]

    with (
        patch("app.graph.nodes.transport.search_serpapi_flights", new=AsyncMock(return_value=[])),
        patch("app.graph.nodes.transport.search_transport_snippets", new=AsyncMock(return_value=[])),
        patch(
            "app.graph.nodes.transport.invoke_structured_with_fallback",
            new=AsyncMock(side_effect=RuntimeError("no key")),
        ),
    ):
        result = await transport_node({"preferences": prefs, "origin_geo": origin_geo, "stops": stops})
        legs = result["transport_legs"]
        assert len(legs) == 3
        assert (legs[0].from_city, legs[0].to_city) == ("Paris", "Lyon")
        assert (legs[1].from_city, legs[1].to_city) == ("Lyon", "Marseille")
        assert (legs[2].from_city, legs[2].to_city) == ("Marseille", "Paris")
        assert all(leg.distance_km > 0 for leg in legs)
        assert any(o.mode == "train" for o in legs[0].options)


async def test_stays_node_per_stop_budget_and_links():
    prefs = TripPreferences(
        origin="London",
        destinations=["Rome", "Florence"],
        start_date="2027-06-01",
        end_date="2027-06-05",
        travelers_count=2,
        budget_amount=2000,
        budget_currency="USD",
        budget_tier="mid-range",
    )
    stops = [
        TripStop(stop_index=0, city="Rome", arrival_date="2027-06-01", departure_date="2027-06-03", nights=2),
        TripStop(stop_index=1, city="Florence", arrival_date="2027-06-03", departure_date="2027-06-05", nights=2),
    ]

    with (
        patch("app.graph.nodes.stays.search_serpapi_hotels", new=AsyncMock(return_value=[])),
        patch("app.graph.nodes.stays.search_neighborhood_stays", new=AsyncMock(return_value=[])),
        patch(
            "app.graph.nodes.stays.invoke_structured_with_fallback",
            new=AsyncMock(side_effect=RuntimeError("no key")),
        ),
    ):
        result = await stays_node({"preferences": prefs, "stops": stops})
        stays = result["stays_by_stop"]
        assert set(stays.keys()) == {0, 1}
        assert len(stays[0]) == 2
        assert stays[0][0].nightly_rate == 175.0
        assert "checkin=2027-06-01" in stays[0][0].booking_url
        assert "adults=2" in stays[0][1].booking_url
