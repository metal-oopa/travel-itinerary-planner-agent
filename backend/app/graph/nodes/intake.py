"""Intake & requirements analyzer node with HITL clarification interrupt."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from langgraph.types import interrupt

from app.graph.state import TripPreferences, TripState, TripStop


def _build_stops_from_prefs(prefs: TripPreferences) -> list[TripStop]:
    """Materialize ordered TripStop objects from preferences."""
    if not prefs.destinations or not prefs.start_date or not prefs.end_date:
        return []
    start = datetime.strptime(prefs.start_date, "%Y-%m-%d").date()
    end = datetime.strptime(prefs.end_date, "%Y-%m-%d").date()
    total_nights = max(1, (end - start).days)
    n_dest = len(prefs.destinations)
    base_nights, extra = divmod(total_nights, n_dest)

    stops: list[TripStop] = []
    cursor = start
    for idx, city in enumerate(prefs.destinations):
        nights = base_nights + (1 if idx < extra else 0)
        if nights == 0:
            nights = 1
        dep = cursor + timedelta(days=nights)
        stops.append(
            TripStop(
                stop_index=idx,
                city=city,
                arrival_date=cursor.isoformat(),
                departure_date=dep.isoformat(),
                nights=nights,
            )
        )
        cursor = dep
    return stops


async def intake_node(state: TripState) -> dict[str, Any]:
    """Validate required trip fields and interrupt for missing details if needed."""
    prefs = state.get("preferences") or TripPreferences()

    missing_fields: list[str] = []
    if not prefs.origin:
        missing_fields.append("origin")
    if not prefs.destinations:
        missing_fields.append("destinations")
    if not prefs.start_date or not prefs.end_date:
        missing_fields.append("dates")
    if prefs.travelers_count < 1:
        missing_fields.append("travelers_count")
    if prefs.budget_amount <= 0:
        missing_fields.append("budget_amount")

    if missing_fields:
        answers = interrupt(
            {
                "type": "clarification",
                "missing_fields": missing_fields,
                "questions": [
                    f"Please provide: {', '.join(missing_fields)}."
                ],
                "extracted_so_far": prefs.model_dump(),
            }
        )
        if isinstance(answers, dict):
            updated = prefs.model_dump()
            for key in (
                "origin",
                "destinations",
                "start_date",
                "end_date",
                "travelers_count",
                "budget_amount",
                "budget_currency",
                "budget_tier",
            ):
                if key in answers and answers[key] not in (None, "", []):
                    updated[key] = answers[key]
            prefs = TripPreferences(**updated)

    stops = _build_stops_from_prefs(prefs)
    return {"preferences": prefs, "stops": stops}
