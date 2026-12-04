"""Accommodations helpers: deterministic Booking.com and Airbnb availability URLs."""

from __future__ import annotations

from urllib.parse import urlencode


def build_booking_url(
    city: str,
    checkin: str,
    checkout: str,
    *,
    adults: int = 1,
) -> str:
    """Build a pre-filled Booking.com availability search URL."""
    params = urlencode(
        {
            "ss": city,
            "checkin": checkin,
            "checkout": checkout,
            "group_adults": max(1, adults),
            "no_rooms": 1,
        }
    )
    return f"https://www.booking.com/searchresults.html?{params}"


def build_airbnb_url(
    city: str,
    checkin: str,
    checkout: str,
    *,
    adults: int = 1,
) -> str:
    """Build a pre-filled Airbnb availability search URL."""
    params = urlencode(
        {
            "query": city,
            "checkin": checkin,
            "checkout": checkout,
            "adults": max(1, adults),
        }
    )
    return f"https://www.airbnb.com/s/{city.replace(' ', '-')}/homes?{params}"
