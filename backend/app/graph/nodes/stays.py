"""Stays specialist node (hotels & Airbnb availability links)."""

from __future__ import annotations

from typing import Any

from app.graph.state import StayOption, TripPreferences, TripState
from app.tools.accommodations import build_airbnb_url, build_booking_url


async def stays_node(state: TripState) -> dict[str, Any]:
    """Generate per-stop stay options with pre-filled availability URLs."""
    prefs = state.get("preferences") or TripPreferences()
    stops = state.get("stops") or []
    stays_by_stop: dict[int, list[StayOption]] = {}

    for stop in stops:
        stays_by_stop[stop.stop_index] = [
            StayOption(
                stay_type="hotel",
                name=f"{stop.city} Central Hotels",
                neighborhood="City Center",
                availability_status="check_link",
                currency=prefs.budget_currency,
                booking_url=build_booking_url(
                    stop.city,
                    stop.arrival_date,
                    stop.departure_date,
                    adults=prefs.travelers_count,
                ),
                lat=stop.geo.lat if stop.geo else None,
                lon=stop.geo.lon if stop.geo else None,
                why_recommended=f"Pre-filtered availability for {stop.nights} nights.",
            ),
            StayOption(
                stay_type="airbnb",
                name=f"{stop.city} Vacation Rentals",
                neighborhood="Local Neighborhoods",
                availability_status="check_link",
                currency=prefs.budget_currency,
                booking_url=build_airbnb_url(
                    stop.city,
                    stop.arrival_date,
                    stop.departure_date,
                    adults=prefs.travelers_count,
                ),
                lat=stop.geo.lat if stop.geo else None,
                lon=stop.geo.lon if stop.geo else None,
                why_recommended=f"Pre-filtered rentals for {prefs.travelers_count} guest(s).",
            ),
        ]

    return {"stays_by_stop": stays_by_stop}
