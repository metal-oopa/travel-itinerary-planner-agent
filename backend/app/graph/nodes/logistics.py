"""Logistics specialist node (FX, visa, SIM, plugs, transit, safety, packing)."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.graph.state import (
    PackingItem,
    StopLogistics,
    TripLogisticsBrief,
    TripPreferences,
    TripState,
    WeatherOverview,
)
from app.llm import invoke_structured_with_fallback
from app.tools.finance_info import search_destination_logistics
from app.tools.search import web_search

logger = logging.getLogger(__name__)


class _StopLogisticsItem(BaseModel):
    stop_index: int
    logistics: StopLogistics


class _LogisticsOutput(BaseModel):
    by_stop: list[_StopLogisticsItem] = Field(default_factory=list)
    brief: TripLogisticsBrief


LOGISTICS_SYSTEM_PROMPT = (
    "You are a travel logistics specialist. Using the destination countries, nationality, "
    "weather conditions, FX rates, and search snippets, produce a practical TripLogisticsBrief "
    "(visa/entry summary, SIM/eSIM tips, power plugs/voltage, tipping/etiquette, safety/emergency "
    "numbers, and a weather-aware packing checklist) plus StopLogistics per stop (airport/station "
    "transfers, local transit pass, tips)."
)


async def logistics_node(state: TripState) -> dict[str, Any]:
    """Research entry, transit, and weather-aware packing logistics in <=1 LLM call."""
    prefs = state.get("preferences") or TripPreferences()
    stops = state.get("stops") or []
    overview = state.get("weather_overview") or WeatherOverview()
    fx_rates = state.get("fx_rates") or {}
    byok = state.get("byok_keys") or {}

    countries = [s.geo.country for s in stops if s.geo and s.geo.country]
    country_task = search_destination_logistics(
        countries, prefs.nationality, tavily_api_key=byok.get("tavily")
    )
    city_tasks = [
        web_search(
            f"{s.city} airport transfer local metro transit pass card",
            max_results=3,
            tavily_api_key=byok.get("tavily"),
        )
        for s in stops
    ]
    results = await asyncio.gather(country_task, *city_tasks)
    country_snippets = results[0]
    city_snippets = {stops[i].stop_index: results[i + 1] for i in range(len(stops))}

    fx_notes = [
        f"1 {prefs.budget_currency.upper()} = {v} {k}"
        for k, v in fx_rates.items()
        if k.upper() != prefs.budget_currency.upper()
    ]
    baseline_packing = [
        PackingItem(category="Documents", item="Passport / ID & digital copies", essential=True),
        PackingItem(category="Tech & Health", item="Universal power adapter & charger", essential=True),
        PackingItem(category="Clothing", item="Comfortable walking shoes & layered outfits", essential=True),
    ]
    if overview.overall_severity != "good":
        baseline_packing.append(
            PackingItem(
                category="Weather Gear",
                item="Compact rain jacket & waterproof umbrella",
                essential=True,
            )
        )

    baseline_by_stop = {
        s.stop_index: StopLogistics(local_transit="Public metro/bus & walkable central districts")
        for s in stops
    }
    baseline_brief = TripLogisticsBrief(
        fx_notes=fx_notes,
        visa_entry_summary=(
            f"Check entry/eTA requirements for {prefs.nationality or 'your passport'} before departure."
        ),
        sim_connectivity="Consider an international eSIM or local airport SIM card.",
        power_plugs="Carry a universal travel adapter matching destination outlets.",
        safety_and_emergency="Keep digital copies of reservations and local emergency numbers handy.",
        packing_checklist=baseline_packing,
    )

    try:
        out = await invoke_structured_with_fallback(
            _LogisticsOutput,
            [
                SystemMessage(content=LOGISTICS_SYSTEM_PROMPT),
                HumanMessage(
                    content=json.dumps(
                        {
                            "nationality": prefs.nationality,
                            "budget_currency": prefs.budget_currency,
                            "fx_notes": fx_notes,
                            "weather_severity": overview.overall_severity,
                            "stops": [
                                {
                                    "stop_index": s.stop_index,
                                    "city": s.city,
                                    "country": s.geo.country if s.geo else "",
                                    "weather_summary": s.weather.summary if s.weather else "",
                                    "transit_snippets": city_snippets.get(s.stop_index, []),
                                }
                                for s in stops
                            ],
                            "country_snippets": country_snippets,
                        }
                    )
                ),
            ],
            gemini_api_key=byok.get("gemini"),
            groq_api_key=byok.get("groq"),
        )
        by_stop = {item.stop_index: item.logistics for item in out.by_stop} or baseline_by_stop
        brief = out.brief
        if not brief.fx_notes and fx_notes:
            brief = brief.model_copy(update={"fx_notes": fx_notes})
        return {"logistics_by_stop": by_stop, "trip_logistics": brief}
    except Exception as exc:
        logger.warning("LLM logistics synthesis skipped/failed, using baseline: %s", exc)

    return {"logistics_by_stop": baseline_by_stop, "trip_logistics": baseline_brief}
