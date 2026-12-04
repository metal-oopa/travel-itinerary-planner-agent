"""Transport specialist node (flights, trains, buses + deterministic deep links)."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.graph.state import TransportLeg, TransportOption, TripPreferences, TripState
from app.llm import invoke_structured_with_fallback
from app.tools.flights_transit import (
    build_google_flights_url,
    build_rome2rio_url,
    search_serpapi_flights,
    search_transport_snippets,
)
from app.tools.places_routing import haversine_km

logger = logging.getLogger(__name__)


class _NormalizedLegs(BaseModel):
    legs: list[TransportLeg] = Field(default_factory=list)


TRANSPORT_SYSTEM_PROMPT = (
    "You are a multi-modal travel transport specialist. Given inter-city legs with "
    "Haversine distances, live search snippets, and any SerpApi flight results, output "
    "2 to 4 realistic TransportOption items per leg matching the user's transport_preferences "
    "(flight, train, bus). Only include train/bus for overland-feasible legs (<1500 km or "
    "explicitly requested). Preserve provided booking_url values and never invent fake operator "
    "URLs—only use URLs present in the search snippets or fallback links provided."
)


async def transport_node(state: TripState) -> dict[str, Any]:
    """Gather deterministic flight/overland data and normalize across legs in <=1 LLM call."""
    prefs = state.get("preferences") or TripPreferences()
    stops = state.get("stops") or []
    origin_geo = state.get("origin_geo")
    byok = state.get("byok_keys") or {}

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

    raw_context: list[dict[str, Any]] = []
    baseline_legs: list[TransportLeg] = []

    async def _prep_leg(idx: int) -> tuple[TransportLeg, dict[str, Any]]:
        from_city, dep_date, lat1, lon1 = points[idx]
        to_city, _, lat2, lon2 = points[idx + 1]
        dist = (
            round(haversine_km(lat1, lon1, lat2, lon2), 1)
            if None not in (lat1, lon1, lat2, lon2)
            else 0.0
        )
        overland_ok = (dist == 0.0 or dist <= 1500.0) or any(
            m in prefs.transport_preferences for m in ("train", "bus")
        )
        serp_task = search_serpapi_flights(
            from_city,
            to_city,
            dep_date,
            adults=prefs.travelers_count,
            currency=prefs.budget_currency,
            serpapi_api_key=byok.get("serpapi"),
        )
        snip_task = search_transport_snippets(
            from_city,
            to_city,
            dep_date,
            include_overland=overland_ok,
            tavily_api_key=byok.get("tavily"),
        )
        serp_opts, snippets = await asyncio.gather(serp_task, snip_task)

        gf_url = build_google_flights_url(
            from_city, to_city, dep_date, travelers=prefs.travelers_count
        )
        r2r_url = build_rome2rio_url(from_city, to_city)

        fallback_opts = list(serp_opts)
        if not fallback_opts:
            fallback_opts.append(
                TransportOption(
                    mode="flight",
                    operator="Google Flights",
                    route_summary=f"{from_city} -> {to_city}",
                    currency=prefs.budget_currency,
                    data_source="estimated_link",
                    booking_url=gf_url,
                )
            )
        if overland_ok:
            fallback_opts.append(
                TransportOption(
                    mode="train",
                    operator="Rome2Rio Multi-Modal",
                    route_summary=f"Rail / Coach options: {from_city} -> {to_city}",
                    currency=prefs.budget_currency,
                    data_source="estimated_link",
                    booking_url=r2r_url,
                )
            )

        leg = TransportLeg(
            leg_index=idx,
            from_city=from_city,
            to_city=to_city,
            departure_date=dep_date,
            distance_km=dist,
            options=fallback_opts,
        )
        ctx = {
            "leg_index": idx,
            "from_city": from_city,
            "to_city": to_city,
            "departure_date": dep_date,
            "distance_km": dist,
            "overland_feasible": overland_ok,
            "google_flights_url": gf_url,
            "rome2rio_url": r2r_url,
            "serpapi_flights": [o.model_dump() for o in serp_opts],
            "search_snippets": snippets,
        }
        return leg, ctx

    prepped = await asyncio.gather(*[_prep_leg(i) for i in range(len(points) - 1)])
    for leg, ctx in prepped:
        baseline_legs.append(leg)
        raw_context.append(ctx)

    try:
        normalized = await invoke_structured_with_fallback(
            _NormalizedLegs,
            [
                SystemMessage(content=TRANSPORT_SYSTEM_PROMPT),
                HumanMessage(
                    content=json.dumps(
                        {
                            "travelers_count": prefs.travelers_count,
                            "budget_currency": prefs.budget_currency,
                            "transport_preferences": prefs.transport_preferences,
                            "custom_requirements": prefs.custom_requirements,
                            "legs": raw_context,
                        }
                    )
                ),
            ],
            gemini_api_key=byok.get("gemini"),
            groq_api_key=byok.get("groq"),
        )
        if normalized.legs:
            return {"transport_legs": normalized.legs}
    except Exception as exc:
        logger.warning("LLM transport normalization skipped/failed, using baseline: %s", exc)

    return {"transport_legs": baseline_legs}
