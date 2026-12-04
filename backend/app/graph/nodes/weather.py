"""Weather check node with Open-Meteo and bad-weather date-pivot interrupt."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from langgraph.types import interrupt

from app.graph.state import (
    AlternativeDateWindow,
    TripPreferences,
    TripState,
    TripStop,
    WeatherOverview,
)
from app.tools.finance_info import fetch_fx_rates
from app.tools.open_meteo import fetch_stop_weather, geocode_city


async def weather_node(state: TripState) -> dict[str, Any]:
    """Geocode origin/stops, check weather, and offer date pivot if weather is bad."""
    prefs = state.get("preferences") or TripPreferences()
    stops = list(state.get("stops") or [])
    overview = state.get("weather_overview") or WeatherOverview()

    origin_geo = state.get("origin_geo")
    if origin_geo is None and prefs.origin:
        origin_geo = await geocode_city(prefs.origin)

    updated_stops: list[TripStop] = []
    worst = "good"
    for stop in stops:
        geo = stop.geo or await geocode_city(stop.city)
        weather = await fetch_stop_weather(geo, stop.arrival_date, stop.departure_date) if geo else None
        if weather and weather.severity == "bad":
            worst = "bad"
        elif weather and weather.severity == "moderate_caution" and worst == "good":
            worst = "moderate_caution"
        updated_stops.append(stop.model_copy(update={"geo": geo, "weather": weather}))

    overview = overview.model_copy(update={"overall_severity": worst})

    if worst == "bad" and overview.weather_decision == "pending" and prefs.start_date and prefs.end_date:
        start = datetime.strptime(prefs.start_date, "%Y-%m-%d").date()
        end = datetime.strptime(prefs.end_date, "%Y-%m-%d").date()
        alt_windows = [
            AlternativeDateWindow(
                start_date=(start + timedelta(days=offset)).isoformat(),
                end_date=(end + timedelta(days=offset)).isoformat(),
                score=0.8,
                weather_summary=f"Alternative window ({'+' if offset > 0 else ''}{offset} days)",
            )
            for offset in (7, 14, -7)
        ]
        decision = interrupt(
            {
                "type": "weather_advisory",
                "severity": worst,
                "summary": "Rough weather is expected for part of your selected dates.",
                "stops": [s.weather.model_dump() if s.weather else {} for s in updated_stops],
                "suggested_dates": [w.model_dump() for w in alt_windows],
                "message": (
                    "Rough weather is expected for part of your selected dates. "
                    "Would you like to switch to a clearer window or continue with your original dates?"
                ),
            }
        )
        if isinstance(decision, dict) and decision.get("action") == "switch_dates":
            new_start = decision.get("start_date", prefs.start_date)
            new_end = decision.get("end_date", prefs.end_date)
            prefs = prefs.model_copy(update={"start_date": new_start, "end_date": new_end})
            overview = overview.model_copy(
                update={"weather_decision": "rescheduled", "alternative_windows": alt_windows}
            )
            return {
                "preferences": prefs,
                "origin_geo": origin_geo,
                "stops": updated_stops,
                "weather_overview": overview,
            }
        overview = overview.model_copy(update={"weather_decision": "approved_anyway"})

    stop_currencies = [s.geo.currency for s in updated_stops if s.geo and s.geo.currency]
    fx_rates = await fetch_fx_rates(prefs.budget_currency, stop_currencies)

    return {
        "origin_geo": origin_geo,
        "stops": updated_stops,
        "weather_overview": overview,
        "fx_rates": fx_rates,
    }
