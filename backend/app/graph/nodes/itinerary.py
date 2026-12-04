"""Itinerary & budget synthesizer node with geo-clustering, backups, and refinement preservation."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.graph.state import (
    ActivityStop,
    BudgetBreakdown,
    DayPlan,
    TripPreferences,
    TripState,
)
from app.llm import invoke_structured_with_fallback
from app.tools.finance_info import convert_to_budget_currency

logger = logging.getLogger(__name__)


class _SynthesizedPlan(BaseModel):
    itinerary: list[DayPlan] = Field(default_factory=list)
    food_total: float = 0.0
    local_transit_and_misc: float = 0.0
    budget_notes: str = ""


ITINERARY_SYSTEM_PROMPT = (
    "You are an expert travel itinerary architect. Build a day-by-day DayPlan list "
    "covering every date across all stops with Morning, Afternoon, and Evening ActivityStops. "
    "Rules:\n"
    "1. Respect each attraction's closed_weekdays for that day's weekday.\n"
    "2. Cluster nearby attractions per day (avoid zigzagging across the city).\n"
    "3. Populate lat/lon on every stop (use attraction coordinates or stop center geo).\n"
    "4. Whenever a stop's weather severity is not 'good', assign a concrete indoor_backup_alternative "
    "to every outdoor ActivityStop.\n"
    "5. If refinement_instruction is provided, modify ONLY the targeted day(s)/stop(s) and preserve "
    "unaffected days from existing_itinerary.\n"
    "6. If validation_issues are provided, explicitly repair those conflicts."
)


def _compute_budget_breakdown(
    state: TripState,
    itinerary: list[DayPlan],
    *,
    food_total: float = 0.0,
    misc_total: float = 0.0,
    notes: str = "",
) -> BudgetBreakdown:
    prefs = state.get("preferences") or TripPreferences()
    fx = state.get("fx_rates") or {}
    dst = prefs.budget_currency.upper()

    transport_total = 0.0
    for leg in state.get("transport_legs") or []:
        priced = [o for o in leg.options if o.estimated_price is not None]
        if priced:
            cheapest = min(priced, key=lambda o: o.estimated_price or 0.0)
            transport_total += convert_to_budget_currency(
                float(cheapest.estimated_price or 0.0) * max(1, prefs.travelers_count),
                cheapest.currency,
                dst,
                fx,
            )

    stays_total = 0.0
    for opts in (state.get("stays_by_stop") or {}).values():
        priced = [s for s in opts if s.total_estimated_cost is not None]
        if priced:
            chosen = priced[0]
            stays_total += convert_to_budget_currency(
                float(chosen.total_estimated_cost or 0.0),
                chosen.currency,
                dst,
                fx,
            )

    activities_total = sum(
        float(stop.estimated_cost or 0.0) * max(1, prefs.travelers_count)
        for day in itinerary
        for stop in day.stops
    )

    total_days = max(1, len(itinerary))
    if food_total <= 0:
        per_day_food = {"budget": 30.0, "mid-range": 60.0, "luxury": 120.0}.get(prefs.budget_tier, 60.0)
        food_total = round(per_day_food * total_days * max(1, prefs.travelers_count), 2)
    if misc_total <= 0:
        misc_total = round(15.0 * total_days * max(1, prefs.travelers_count), 2)

    grand = round(transport_total + stays_total + food_total + activities_total + misc_total, 2)
    within = True if prefs.budget_amount <= 0 else grand <= prefs.budget_amount * 1.15

    return BudgetBreakdown(
        currency=dst,
        transport_total=round(transport_total, 2),
        stays_total=round(stays_total, 2),
        food_total=round(food_total, 2),
        activities_total=round(activities_total, 2),
        local_transit_and_misc=round(misc_total, 2),
        grand_total=grand,
        within_budget=within,
        budget_notes=notes or (
            "Within target budget." if within else "Estimated total exceeds target budget by >15%."
        ),
    )


def _build_baseline_itinerary(state: TripState) -> list[DayPlan]:
    stops = state.get("stops") or []
    attractions_by_stop = state.get("attractions_by_stop") or {}
    days: list[DayPlan] = []
    day_num = 1

    for stop in stops:
        start = datetime.strptime(stop.arrival_date, "%Y-%m-%d").date()
        candidates = list(attractions_by_stop.get(stop.stop_index) or [])
        indoor_pool = [a for a in candidates if a.indoor]
        cursor_idx = 0

        for offset in range(stop.nights):
            current = start + timedelta(days=offset)
            weekday = current.strftime("%A")
            weather_note = stop.weather.summary if stop.weather else ""
            day_stops: list[ActivityStop] = []

            for slot in ("Morning", "Afternoon", "Evening"):
                chosen = None
                for _ in range(len(candidates)):
                    cand = candidates[cursor_idx % len(candidates)]
                    cursor_idx += 1
                    if weekday not in cand.closed_weekdays:
                        chosen = cand
                        break
                if chosen:
                    backup = (
                        indoor_pool[0].name
                        if (not chosen.indoor and indoor_pool)
                        else ("Local museum or covered market" if not chosen.indoor else None)
                    )
                    day_stops.append(
                        ActivityStop(
                            time_slot=slot,
                            title=chosen.name,
                            category=chosen.category or "Sightseeing",
                            lat=chosen.lat if chosen.lat is not None else (stop.geo.lat if stop.geo else None),
                            lon=chosen.lon if chosen.lon is not None else (stop.geo.lon if stop.geo else None),
                            estimated_cost=chosen.estimated_cost,
                            indoor=chosen.indoor,
                            indoor_backup_alternative=backup,
                        )
                    )
                else:
                    day_stops.append(
                        ActivityStop(
                            time_slot=slot,
                            title=f"{stop.city} {slot} Exploration",
                            category="Sightseeing",
                            lat=stop.geo.lat if stop.geo else None,
                            lon=stop.geo.lon if stop.geo else None,
                            indoor=slot == "Evening",
                            indoor_backup_alternative="Local cafe or gallery",
                        )
                    )

            days.append(
                DayPlan(
                    day_number=day_num,
                    date=current.isoformat(),
                    weekday=weekday,
                    stop_city=stop.city,
                    theme=f"Exploring {stop.city}",
                    weather_note=weather_note,
                    stops=day_stops,
                )
            )
            day_num += 1
    return days


async def itinerary_node(state: TripState) -> dict[str, Any]:
    """Synthesize or refine day-by-day itinerary and FX-normalized budget."""
    prefs = state.get("preferences") or TripPreferences()
    stops = state.get("stops") or []
    byok = state.get("byok_keys") or {}

    if not stops:
        return {"itinerary": [], "budget": BudgetBreakdown(currency=prefs.budget_currency)}

    baseline = _build_baseline_itinerary(state)
    payload = {
        "preferences": prefs.model_dump(),
        "stops": [s.model_dump() for s in stops],
        "attractions_by_stop": {
            str(k): [a.model_dump() for a in v]
            for k, v in (state.get("attractions_by_stop") or {}).items()
        },
        "existing_itinerary": [d.model_dump() for d in (state.get("itinerary") or [])],
        "refinement_instruction": state.get("refinement_instruction"),
        "validation_issues": state.get("validation_issues") or [],
    }

    try:
        synth = await invoke_structured_with_fallback(
            _SynthesizedPlan,
            [
                SystemMessage(content=ITINERARY_SYSTEM_PROMPT),
                HumanMessage(content=json.dumps(payload)),
            ],
            gemini_api_key=byok.get("gemini"),
            groq_api_key=byok.get("groq"),
        )
        if synth.itinerary:
            budget = _compute_budget_breakdown(
                state,
                synth.itinerary,
                food_total=synth.food_total,
                misc_total=synth.local_transit_and_misc,
                notes=synth.budget_notes,
            )
            return {
                "itinerary": synth.itinerary,
                "budget": budget,
                "refinement_instruction": None,
            }
    except Exception as exc:
        logger.warning("LLM itinerary synthesis skipped/failed, using baseline: %s", exc)

    budget = _compute_budget_breakdown(state, baseline)
    return {
        "itinerary": baseline,
        "budget": budget,
        "refinement_instruction": None,
    }
