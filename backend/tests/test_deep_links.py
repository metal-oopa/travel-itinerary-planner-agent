"""Deterministic deep-link URL builder tests for flights, stays, and multi-modal transit."""

from urllib.parse import parse_qs, urlparse

from app.tools.accommodations import build_airbnb_url, build_booking_url
from app.tools.flights_transit import build_google_flights_url, build_rome2rio_url


def test_google_flights_deep_link_params():
    url = build_google_flights_url(
        "New York",
        "Tokyo",
        "2027-04-10",
        return_date="2027-04-20",
        travelers=3,
    )
    parsed = urlparse(url)
    assert parsed.netloc == "www.google.com"
    assert parsed.path == "/travel/flights"
    qs = parse_qs(parsed.query)
    q = qs["q"][0]
    assert "New York" in q
    assert "Tokyo" in q
    assert "2027-04-10" in q
    assert "2027-04-20" in q
    assert "3 adults" in q


def test_rome2rio_deep_link():
    url = build_rome2rio_url("San Francisco", "Los Angeles")
    assert url == "https://www.rome2rio.com/map/San+Francisco/Los+Angeles"


def test_booking_and_airbnb_deep_links():
    booking = build_booking_url("Florence", "2027-06-01", "2027-06-05", adults=4)
    b_qs = parse_qs(urlparse(booking).query)
    assert b_qs["ss"] == ["Florence"]
    assert b_qs["checkin"] == ["2027-06-01"]
    assert b_qs["checkout"] == ["2027-06-05"]
    assert b_qs["group_adults"] == ["4"]

    airbnb = build_airbnb_url("Florence", "2027-06-01", "2027-06-05", adults=4)
    a_qs = parse_qs(urlparse(airbnb).query)
    assert a_qs["query"] == ["Florence"]
    assert a_qs["checkin"] == ["2027-06-01"]
    assert a_qs["checkout"] == ["2027-06-05"]
    assert a_qs["adults"] == ["4"]
