"""Logistics specialist node (FX, visa, SIM, transit, packing)."""

from __future__ import annotations

from typing import Any

from app.graph.state import (
    PackingItem,
    StopLogistics,
    TripLogisticsBrief,
    TripState,
    WeatherOverview,
)


async def logistics_node(state: TripState) -> dict[str, Any]:
    """Assemble initial trip logistics and weather-aware packing checklist."""
    stops = state.get("stops") or []
    overview = state.get("weather_overview") or WeatherOverview()
    fx_rates = state.get("fx_rates") or {}

    logistics_by_stop = {
        s.stop_index: StopLogistics(local_transit="Public transit & walkable core")
        for s in stops
    }

    packing = [
        PackingItem(category="Documents", item="Passport / ID & digital copies", essential=True),
        PackingItem(category="Tech & Health", item="Universal power adapter & charger", essential=True),
    ]
    if overview.overall_severity != "good":
        packing.append(
            PackingItem(
                category="Weather Gear",
                item="Compact rain jacket & waterproof umbrella",
                essential=True,
            )
        )

    fx_notes = [f"1 {k} = {v}" for k, v in fx_rates.items()]
    brief = TripLogisticsBrief(
        fx_notes=fx_notes,
        packing_checklist=packing,
    )
    return {"logistics_by_stop": logistics_by_stop, "trip_logistics": brief}
