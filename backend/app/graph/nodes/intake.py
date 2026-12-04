"""Intake & requirements analyzer node with LLM extraction and HITL clarification."""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.types import interrupt

from app.graph.state import TripPreferences, TripState, TripStop
from app.llm import invoke_structured_with_fallback

logger = logging.getLogger(__name__)

INTAKE_SYSTEM_PROMPT = (
    "You are a travel requirements extractor. Extract only facts explicitly stated "
    "in the user's request. Leave unstated fields empty/default (empty string, empty list, "
    "0 for budget_amount). Today's date is {today}. Resolve relative dates only if unambiguous; "
    "otherwise leave start_date and end_date empty. Capture any special constraints "
    "(dietary, mobility, pace, visa nationality, avoiding overnight buses, etc.)."
)


def _merge_preferences(extracted: TripPreferences, explicit: TripPreferences) -> TripPreferences:
    """Merge LLM-extracted preferences with explicit form overrides (explicit wins)."""
    merged = extracted.model_dump()
    for field, val in explicit.model_dump().items():
        if field in ("transport_preferences", "stay_preferences"):
            if val and val != ["any"]:
                merged[field] = val
        elif isinstance(val, bool):
            if field in explicit.model_fields_set:
                merged[field] = val
        elif val not in (None, "", [], 0, 0.0):
            merged[field] = val
    return TripPreferences(**merged)


def _propose_stops(prefs: TripPreferences) -> list[TripStop]:
    """Materialize ordered TripStop objects from preferences with balanced night split."""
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
        nights = max(1, base_nights + (1 if idx < extra else 0))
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


def _missing_baseline_fields(prefs: TripPreferences) -> list[str]:
    missing: list[str] = []
    if not prefs.origin:
        missing.append("origin")
    if not prefs.destinations:
        missing.append("destinations")
    if not prefs.start_date or not prefs.end_date:
        missing.append("dates")
    if prefs.travelers_count < 1:
        missing.append("travelers_count")
    if prefs.budget_amount <= 0:
        missing.append("budget_amount")
    return missing


async def intake_node(state: TripState) -> dict[str, Any]:
    """Extract requirements, propose multi-stop night splits, and interrupt if incomplete."""
    prefs = state.get("preferences") or TripPreferences()
    prompt = (state.get("user_prompt") or "").strip()
    byok = state.get("byok_keys") or {}

    if prompt and _missing_baseline_fields(prefs):
        try:
            extracted = await invoke_structured_with_fallback(
                TripPreferences,
                [
                    SystemMessage(content=INTAKE_SYSTEM_PROMPT.format(today=date.today().isoformat())),
                    HumanMessage(content=prompt),
                ],
                gemini_api_key=byok.get("gemini"),
                groq_api_key=byok.get("groq"),
            )
            prefs = _merge_preferences(extracted, prefs)
        except Exception as exc:
            logger.warning("LLM intake extraction skipped/failed: %s", exc)

    missing_fields = _missing_baseline_fields(prefs)
    proposed_stops = _propose_stops(prefs)
    needs_split_confirm = len(prefs.destinations) >= 2 and not state.get("stops")

    if missing_fields or needs_split_confirm:
        questions: list[str] = []
        if missing_fields:
            questions.append(f"Please provide: {', '.join(missing_fields)}.")
        if needs_split_confirm and proposed_stops:
            split_str = ", ".join(f"{s.city} ({s.nights}n)" for s in proposed_stops)
            questions.append(f"Confirm or adjust your multi-stop night split: {split_str}.")

        answers = interrupt(
            {
                "type": "clarification",
                "missing_fields": missing_fields,
                "proposed_stops": [s.model_dump() for s in proposed_stops],
                "questions": questions,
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
                "round_trip",
            ):
                if key in answers and answers[key] not in (None, "", []):
                    updated[key] = answers[key]
            prefs = TripPreferences(**updated)

            if isinstance(answers.get("proposed_stops"), list) and answers["proposed_stops"]:
                stops = [TripStop(**s) for s in answers["proposed_stops"]]
                return {"preferences": prefs, "stops": stops}

    stops = _propose_stops(prefs)
    return {"preferences": prefs, "stops": stops}
