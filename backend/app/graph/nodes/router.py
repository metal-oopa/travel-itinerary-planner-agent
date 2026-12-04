"""Entry & refinement router node."""

from __future__ import annotations

import logging
from typing import Any, Literal

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from app.graph.state import TripState
from app.llm import invoke_structured_with_fallback

logger = logging.getLogger(__name__)


class _RouteDecision(BaseModel):
    target: Literal["intake", "weather", "transport", "stays", "itinerary"]


ROUTER_SYSTEM_PROMPT = (
    "Classify the user's trip refinement request into the minimal target node:\n"
    "- 'intake': adding, removing, or reordering destination cities or changing nights per stop.\n"
    "- 'weather': changing travel dates or rescheduling the trip window.\n"
    "- 'transport': changing flights, trains, buses, or inter-city travel modes.\n"
    "- 'stays': changing hotels, Airbnbs, accommodation budget, or neighborhoods.\n"
    "- 'itinerary': swapping activities, adjusting daily pace, adding food/day-trips, or general schedule edits."
)


def _keyword_route(instruction: str) -> str:
    text = instruction.lower()
    if any(k in text for k in ("stop", "city", "cities", "night", "reorder")):
        return "intake"
    if any(k in text for k in ("date", "reschedule", "month", "week")):
        return "weather"
    if any(k in text for k in ("flight", "train", "bus", "transport")):
        return "transport"
    if any(k in text for k in ("hotel", "airbnb", "stay", "hostel", "neighborhood")):
        return "stays"
    return "itinerary"


async def router_node(state: TripState) -> dict[str, Any]:
    """Classify whether the incoming message is a new trip or a targeted refinement."""
    if not state.get("itinerary"):
        return {"active_refinement_target": "new_trip"}

    instruction = (state.get("refinement_instruction") or "").strip()
    if not instruction:
        return {"active_refinement_target": "itinerary"}

    byok = state.get("byok_keys") or {}
    try:
        decision = await invoke_structured_with_fallback(
            _RouteDecision,
            [
                SystemMessage(content=ROUTER_SYSTEM_PROMPT),
                HumanMessage(content=instruction),
            ],
            gemini_api_key=byok.get("gemini"),
            groq_api_key=byok.get("groq"),
        )
        return {"active_refinement_target": decision.target}
    except Exception as exc:
        logger.warning("LLM router skipped/failed, using keyword fallback: %s", exc)
        return {"active_refinement_target": _keyword_route(instruction)}
