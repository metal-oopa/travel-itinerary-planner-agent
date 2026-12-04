"""Itinerary & budget synthesizer node."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from app.graph.state import (
    ActivityStop,
    BudgetBreakdown,
    DayPlan,
    TripPreferences,
    TripState,
)


async def itinerary_node(state: TripState) -> dict[str, Any]:
    """Build day-by-day schedule skeleton across all TripStops."""
    prefs = state.get("preferences") or TripPreferences()
    stops = state.get("stops") or []
    days: list[DayPlan] = []
    day_num = 1

    for stop in stops:
        start = datetime.strptime(stop.arrival_date, "%Y-%m-%d").date()
        for offset in range(stop.nights):
            current = start + timedelta(days=offset)
            weather_note = stop.weather.summary if stop.weather else ""
            days.append(
                DayPlan(
                    day_number=day_num,
                    date=current.isoformat(),
                    weekday=current.strftime("%A"),
                    stop_city=stop.city,
                    theme=f"Exploring {stop.city}",
                    weather_note=weather_note,
                    stops=[
                        ActivityStop(
                            time_slot="Morning",
                            title=f"{stop.city} City Walk",
                            category="Sightseeing",
                            lat=stop.geo.lat if stop.geo else None,
                            lon=stop.geo.lon if stop.geo else None,
                            indoor=False,
                            indoor_backup_alternative="Local museum or covered market",
                        )
                    ],
                )
            )
            day_num += 1

    budget = BudgetBreakdown(
        currency=prefs.budget_currency,
        within_budget=True,
        budget_notes="Baseline estimate; detailed breakdown populated during full planning.",
    )
    return {"itinerary": days, "budget": budget}
