"""Stays specialist node (per-stop hotels & Airbnb availability + booking links)."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.graph.state import StayOption, TripPreferences, TripState
from app.llm import invoke_structured_with_fallback
from app.tools.accommodations import (
    build_airbnb_url,
    build_booking_url,
    search_neighborhood_stays,
    search_serpapi_hotels,
)

logger = logging.getLogger(__name__)


class _StopStays(BaseModel):
    stop_index: int
    options: list[StayOption] = Field(default_factory=list)


class _NormalizedStays(BaseModel):
    stops: list[_StopStays] = Field(default_factory=list)


STAYS_SYSTEM_PROMPT = (
    "You are an accommodations specialist. Given per-stop nightly budget targets, "
    "SerpApi Google Hotels live results (if any), neighborhood search snippets, and "
    "pre-filled Booking.com / Airbnb availability URLs, curate 2 to 4 StayOption items "
    "per stop matching stay_preferences. Keep provided booking_url values intact (never "
    "fabricate property-specific URLs). Highlight neighborhood rationale and weather/transit fit."
)


async def stays_node(state: TripState) -> dict[str, Any]:
    """Find per-stop hotels and Airbnb/rental options in <=1 structured LLM call."""
    prefs = state.get("preferences") or TripPreferences()
    stops = state.get("stops") or []
    byok = state.get("byok_keys") or {}

    if not stops:
        return {"stays_by_stop": {}}

    total_nights = max(1, sum(s.nights for s in stops))
    tier_factor = {"budget": 0.25, "mid-range": 0.35, "luxury": 0.45}.get(prefs.budget_tier, 0.35)
    nightly_target = round((prefs.budget_amount * tier_factor) / total_nights, 2) if prefs.budget_amount > 0 else 120.0

    baseline_by_stop: dict[int, list[StayOption]] = {}
    raw_context: list[dict[str, Any]] = []

    async def _prep_stop(stop):
        serp_task = search_serpapi_hotels(
            stop.city,
            stop.arrival_date,
            stop.departure_date,
            adults=prefs.travelers_count,
            currency=prefs.budget_currency,
            serpapi_api_key=byok.get("serpapi"),
        )
        snip_task = search_neighborhood_stays(
            stop.city,
            prefs.budget_tier,
            tavily_api_key=byok.get("tavily"),
        )
        live_hotels, snippets = await asyncio.gather(serp_task, snip_task)
        booking_url = build_booking_url(
            stop.city, stop.arrival_date, stop.departure_date, adults=prefs.travelers_count
        )
        airbnb_url = build_airbnb_url(
            stop.city, stop.arrival_date, stop.departure_date, adults=prefs.travelers_count
        )

        fallback_opts = list(live_hotels)
        if not fallback_opts:
            fallback_opts.append(
                StayOption(
                    stay_type="hotel",
                    name=f"{stop.city} Central Hotels",
                    neighborhood="City Center",
                    availability_status="check_link",
                    nightly_rate=nightly_target,
                    total_estimated_cost=round(nightly_target * stop.nights, 2),
                    currency=prefs.budget_currency,
                    booking_url=booking_url,
                    lat=stop.geo.lat if stop.geo else None,
                    lon=stop.geo.lon if stop.geo else None,
                    why_recommended=f"Pre-filtered availability for {stop.nights} nights.",
                )
            )
        fallback_opts.append(
            StayOption(
                stay_type="airbnb",
                name=f"{stop.city} Vacation Rentals",
                neighborhood="Local Neighborhoods",
                availability_status="check_link",
                nightly_rate=nightly_target,
                total_estimated_cost=round(nightly_target * stop.nights, 2),
                currency=prefs.budget_currency,
                booking_url=airbnb_url,
                lat=stop.geo.lat if stop.geo else None,
                lon=stop.geo.lon if stop.geo else None,
                why_recommended=f"Pre-filtered rentals for {prefs.travelers_count} guest(s).",
            )
        )
        ctx = {
            "stop_index": stop.stop_index,
            "city": stop.city,
            "nights": stop.nights,
            "nightly_target": nightly_target,
            "booking_url": booking_url,
            "airbnb_url": airbnb_url,
            "live_hotels": [h.model_dump() for h in live_hotels],
            "neighborhood_snippets": snippets,
        }
        return stop.stop_index, fallback_opts, ctx

    prepped = await asyncio.gather(*[_prep_stop(s) for s in stops])
    for stop_idx, opts, ctx in prepped:
        baseline_by_stop[stop_idx] = opts
        raw_context.append(ctx)

    try:
        normalized = await invoke_structured_with_fallback(
            _NormalizedStays,
            [
                SystemMessage(content=STAYS_SYSTEM_PROMPT),
                HumanMessage(
                    content=json.dumps(
                        {
                            "budget_currency": prefs.budget_currency,
                            "budget_tier": prefs.budget_tier,
                            "stay_preferences": prefs.stay_preferences,
                            "travelers_count": prefs.travelers_count,
                            "stops": raw_context,
                        }
                    )
                ),
            ],
            gemini_api_key=byok.get("gemini"),
            groq_api_key=byok.get("groq"),
        )
        if normalized.stops:
            curated = {s.stop_index: s.options for s in normalized.stops if s.options}
            if curated:
                return {"stays_by_stop": curated}
    except Exception as exc:
        logger.warning("LLM stays curation skipped/failed, using baseline: %s", exc)

    return {"stays_by_stop": baseline_by_stop}
