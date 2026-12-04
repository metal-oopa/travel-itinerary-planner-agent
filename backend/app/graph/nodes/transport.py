"""Transport specialist node (flights, trains, buses + deep links)."""

from __future__ import annotations

from typing import Any

from app.graph.state import TransportLeg, TransportOption, TripPreferences, TripState
from app.tools.flights_transit import build_google_flights_url, build_rome2rio_url
from app.tools.places_routing import haversine_km


async def transport_node(state: TripState) -> dict[str, Any]:
    """Build inter-city transport legs with deterministic deep links."""
    prefs = state.get("preferences") or TripPreferences()
    stops = state.get("stops") or []
    origin_geo = state.get("origin_geo")

    if not stops:
        return {"transport_legs": []}

    points: list[tuple[str, str, float | None, float | None]] = [
        (
            prefs.origin or "Origin",
            stops[0].arrival_date,
            origin_geo.lat if origin_geo else None,
            origin_geo.lon if origin_geo else None,
        )
    ]
    for s in stops:
        points.append(
            (
                s.city,
                s.departure_date,
                s.geo.lat if s.geo else None,
                s.geo.lon if s.geo else None,
            )
        )
    if prefs.round_trip and prefs.origin:
        points.append(
            (
                prefs.origin,
                stops[-1].departure_date,
                origin_geo.lat if origin_geo else None,
                origin_geo.lon if origin_geo else None,
            )
        )

    legs: list[TransportLeg] = []
    for idx in range(len(points) - 1):
        from_city, dep_date, lat1, lon1 = points[idx]
        to_city, _, lat2, lon2 = points[idx + 1]
        dist = (
            round(haversine_km(lat1, lon1, lat2, lon2), 1)
            if None not in (lat1, lon1, lat2, lon2)
            else 0.0
        )
        options = [
            TransportOption(
                mode="flight",
                operator="Google Flights",
                route_summary=f"{from_city} -> {to_city}",
                data_source="estimated_link",
                booking_url=build_google_flights_url(
                    from_city,
                    to_city,
                    dep_date,
                    travelers=prefs.travelers_count,
                ),
            ),
            TransportOption(
                mode="train",
                operator="Rome2Rio Multi-Modal",
                route_summary=f"Rail / Coach options: {from_city} -> {to_city}",
                data_source="estimated_link",
                booking_url=build_rome2rio_url(from_city, to_city),
            ),
        ]
        legs.append(
            TransportLeg(
                leg_index=idx,
                from_city=from_city,
                to_city=to_city,
                departure_date=dep_date,
                distance_km=dist,
                options=options,
            )
        )

    return {"transport_legs": legs}
