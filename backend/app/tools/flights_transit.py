"""Flights, trains, buses search helpers and deterministic deep link builders."""

from __future__ import annotations

from urllib.parse import quote_plus


def build_google_flights_url(
    origin: str,
    destination: str,
    departure_date: str,
    *,
    return_date: str | None = None,
    travelers: int = 1,
) -> str:
    """Build a pre-filled Google Flights search URL."""
    query = f"Flights from {origin} to {destination} on {departure_date}"
    if return_date:
        query += f" returning {return_date}"
    if travelers > 1:
        query += f" for {travelers} adults"
    return f"https://www.google.com/travel/flights?q={quote_plus(query)}"


def build_rome2rio_url(origin: str, destination: str) -> str:
    """Build a deterministic Rome2Rio multi-modal route comparison URL."""
    o = quote_plus(origin.strip())
    d = quote_plus(destination.strip())
    return f"https://www.rome2rio.com/map/{o}/{d}"
