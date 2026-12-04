"""Attractions specialist node (date, weekday, and season-aware POIs & events)."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.graph.state import AttractionCandidate, TripPreferences, TripState
from app.llm import invoke_structured_with_fallback
from app.tools.places_routing import fetch_city_pois
from app.tools.search import web_search

logger = logging.getLogger(__name__)


class _StopAttractions(BaseModel):
    stop_index: int
    attractions: list[AttractionCandidate] = Field(default_factory=list)


class _NormalizedAttractions(BaseModel):
    stops: list[_StopAttractions] = Field(default_factory=list)


ATTRACTIONS_SYSTEM_PROMPT = (
    "You are a local attractions and cultural events specialist. Given each stop's "
    "dates, sunrise/sunset times, POI coordinates (Overpass/Geoapify), and live web "
    "search snippets on seasonal hours, closures, and local festivals, curate 6 to 10 "
    "AttractionCandidate items per stop matching the user's interests. Set indoor=true "
    "for museums, galleries, covered markets, and indoor venues; populate closed_weekdays "
    "(e.g. ['Monday']) when known; set best_time_of_day ('morning', 'afternoon', 'evening', 'any'); "
    "and include accurate lat/lon coordinates."
)


async def attractions_node(state: TripState) -> dict[str, Any]:
    """Curate date/time/season-aware attractions and events across stops in <=1 LLM call."""
    prefs = state.get("preferences") or TripPreferences()
    stops = state.get("stops") or []
    byok = state.get("byok_keys") or {}

    if not stops:
        return {"attractions_by_stop": {}}

    baseline_by_stop: dict[int, list[AttractionCandidate]] = {}
    raw_context: list[dict[str, Any]] = []

    async def _prep_stop(stop):
        pois_task = (
            fetch_city_pois(stop.geo.lat, stop.geo.lon)
            if stop.geo
            else asyncio.sleep(0, result=[])
        )
        interests_str = " ".join(prefs.interests[:3]) or "top sights food culture"
        search_task = web_search(
            f"{stop.city} {interests_str} museum closing days events {stop.arrival_date} {stop.departure_date}",
            max_results=4,
            tavily_api_key=byok.get("tavily"),
        )
        pois, snippets = await asyncio.gather(pois_task, search_task)

        fallback = [
            AttractionCandidate(
                name=p["name"],
                category=p.get("category") or "sightseeing",
                lat=p.get("lat"),
                lon=p.get("lon"),
                indoor=p.get("category") in ("museum", "gallery"),
            )
            for p in pois[:8]
            if p.get("name")
        ]
        if not fallback and stop.geo:
            fallback = [
                AttractionCandidate(
                    name=f"{stop.city} Historic Center",
                    category="sightseeing",
                    lat=stop.geo.lat,
                    lon=stop.geo.lon,
                    indoor=False,
                    best_time_of_day="morning",
                ),
                AttractionCandidate(
                    name=f"{stop.city} National Museum",
                    category="museum",
                    lat=stop.geo.lat,
                    lon=stop.geo.lon,
                    indoor=True,
                    best_time_of_day="afternoon",
                ),
            ]
        ctx = {
            "stop_index": stop.stop_index,
            "city": stop.city,
            "arrival_date": stop.arrival_date,
            "departure_date": stop.departure_date,
            "center_geo": stop.geo.model_dump() if stop.geo else None,
            "sunrise_sunset": [
                {"date": d.date, "sunrise": d.sunrise, "sunset": d.sunset}
                for d in (stop.weather.days if stop.weather else [])[:3]
            ],
            "osm_pois": pois,
            "event_and_closure_snippets": snippets,
        }
        return stop.stop_index, fallback, ctx

    prepped = await asyncio.gather(*[_prep_stop(s) for s in stops])
    for stop_idx, fallback, ctx in prepped:
        baseline_by_stop[stop_idx] = fallback
        raw_context.append(ctx)

    try:
        curated = await invoke_structured_with_fallback(
            _NormalizedAttractions,
            [
                SystemMessage(content=ATTRACTIONS_SYSTEM_PROMPT),
                HumanMessage(
                    content=json.dumps(
                        {
                            "interests": prefs.interests,
                            "dietary_notes": prefs.dietary_notes,
                            "mobility_notes": prefs.mobility_notes,
                            "custom_requirements": prefs.custom_requirements,
                            "budget_currency": prefs.budget_currency,
                            "stops": raw_context,
                        }
                    )
                ),
            ],
            gemini_api_key=byok.get("gemini"),
            groq_api_key=byok.get("groq"),
        )
        if curated.stops:
            result = {s.stop_index: s.attractions for s in curated.stops if s.attractions}
            if result:
                return {"attractions_by_stop": result}
    except Exception as exc:
        logger.warning("LLM attractions curation skipped/failed, using baseline: %s", exc)

    return {"attractions_by_stop": baseline_by_stop}
