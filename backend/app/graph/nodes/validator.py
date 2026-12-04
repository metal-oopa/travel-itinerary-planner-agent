"""Validator critic node for weekday closures, transit distance, budget, and coverage."""

from __future__ import annotations

from typing import Any

from app.graph.state import BudgetBreakdown, TripPreferences, TripState
from app.tools.places_routing import haversine_km

MAX_DAILY_INTRACITY_KM = 45.0


async def validator_node(state: TripState) -> dict[str, Any]:
    """Verify schedule conflicts, daily transit distance, coordinates, and budget."""
    attempts = int(state.get("validation_attempts") or 0) + 1
    itinerary = state.get("itinerary") or []
    prefs = state.get("preferences") or TripPreferences()
    stops = state.get("stops") or []
    budget = state.get("budget") or BudgetBreakdown(currency=prefs.budget_currency)
    attractions_by_stop = state.get("attractions_by_stop") or {}

    closed_map: dict[str, set[str]] = {}
    for candidates in attractions_by_stop.values():
        for cand in candidates:
            if cand.closed_weekdays:
                closed_map[cand.name.lower()] = {w.lower() for w in cand.closed_weekdays}

    issues: list[str] = []
    if not itinerary:
        issues.append("Itinerary has no scheduled days.")

    expected_days = sum(s.nights for s in stops)
    if expected_days > 0 and len(itinerary) < expected_days:
        issues.append(
            f"Itinerary covers {len(itinerary)} day(s) but {expected_days} day(s) are expected."
        )

    for day in itinerary:
        day_dist = 0.0
        prev_coords: tuple[float, float] | None = None
        for act in day.stops:
            closed_days = closed_map.get(act.title.lower(), set())
            if day.weekday.lower() in closed_days:
                issues.append(
                    f"Day {day.day_number} ({day.weekday}): '{act.title}' is closed on {day.weekday}."
                )
            if act.lat is None or act.lon is None:
                issues.append(
                    f"Day {day.day_number}: '{act.title}' is missing map coordinates."
                )
            else:
                if prev_coords is not None:
                    day_dist += haversine_km(prev_coords[0], prev_coords[1], act.lat, act.lon)
                prev_coords = (act.lat, act.lon)

        if day_dist > MAX_DAILY_INTRACITY_KM:
            issues.append(
                f"Day {day.day_number} intra-city travel ({day_dist:.1f} km) exceeds {MAX_DAILY_INTRACITY_KM:.0f} km."
            )

    if prefs.budget_amount > 0 and budget.grand_total > prefs.budget_amount * 1.15:
        issues.append(
            f"Estimated total ({budget.grand_total} {budget.currency}) exceeds budget "
            f"({prefs.budget_amount} {prefs.budget_currency}) by >15%."
        )

    warnings: list[str] = []
    if issues and attempts >= 2:
        warnings.extend(issues)
        issues = []

    return {
        "validation_attempts": attempts,
        "validation_issues": issues,
        "validation_warnings": warnings,
    }
