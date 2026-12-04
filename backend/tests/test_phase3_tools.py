"""Tests for places/routing helpers and attractions specialist fallback."""

from unittest.mock import AsyncMock, patch

from app.graph.nodes.attractions import attractions_node
from app.graph.state import GeoPoint, TripPreferences, TripStop
from app.tools.places_routing import estimate_route_minutes


async def test_estimate_route_minutes_haversine_fallback():
    with patch("app.tools.places_routing.httpx.AsyncClient", side_effect=RuntimeError("offline")):
        dist, mins = await estimate_route_minutes(48.8566, 2.3522, 48.8606, 2.3376)
        assert 0.5 < dist < 2.0
        assert mins >= 5


async def test_attractions_node_uses_pois_when_llm_unavailable():
    prefs = TripPreferences(destinations=["Rome"], interests=["museums"])
    stops = [
        TripStop(
            stop_index=0,
            city="Rome",
            arrival_date="2027-05-01",
            departure_date="2027-05-04",
            nights=3,
            geo=GeoPoint(city="Rome", lat=41.9, lon=12.5, currency="EUR"),
        )
    ]
    fake_pois = [
        {"name": "Colosseum", "category": "attraction", "lat": 41.8902, "lon": 12.4922},
        {"name": "Capitoline Museums", "category": "museum", "lat": 41.893, "lon": 12.4828},
    ]
    with (
        patch("app.graph.nodes.attractions.fetch_city_pois", new=AsyncMock(return_value=fake_pois)),
        patch("app.graph.nodes.attractions.web_search", new=AsyncMock(return_value=[])),
        patch(
            "app.graph.nodes.attractions.invoke_structured_with_fallback",
            new=AsyncMock(side_effect=RuntimeError("no key")),
        ),
    ):
        res = await attractions_node({"preferences": prefs, "stops": stops})
        items = res["attractions_by_stop"][0]
        assert len(items) == 2
        assert items[1].indoor is True
