"""Smoke tests verifying backend imports, graph compilation, and deterministic tools."""

from app.graph.builder import build_trip_graph
from app.tools.accommodations import build_airbnb_url, build_booking_url
from app.tools.flights_transit import build_google_flights_url, build_rome2rio_url
from app.tools.places_routing import haversine_km


def test_graph_compiles():
    graph = build_trip_graph()
    assert graph is not None


def test_deterministic_deep_links():
    gf = build_google_flights_url("London", "Tokyo", "2027-04-01", travelers=2)
    assert "google.com/travel/flights" in gf
    assert "Tokyo" in gf

    r2r = build_rome2rio_url("Paris", "Lyon")
    assert r2r == "https://www.rome2rio.com/map/Paris/Lyon"

    bk = build_booking_url("Kyoto", "2027-04-01", "2027-04-05", adults=2)
    assert "booking.com" in bk
    assert "checkin=2027-04-01" in bk
    assert "group_adults=2" in bk

    ab = build_airbnb_url("Kyoto", "2027-04-01", "2027-04-05", adults=2)
    assert "airbnb.com" in ab
    assert "adults=2" in ab


def test_haversine_distance():
    # London to Paris is ~344 km
    dist = haversine_km(51.5074, -0.1278, 48.8566, 2.3522)
    assert 330 < dist < 360
