"""Entry & refinement router node."""

from __future__ import annotations

from typing import Any

from app.graph.state import TripState


async def router_node(state: TripState) -> dict[str, Any]:
    """Classify whether the incoming message is a new trip or a targeted refinement."""
    if not state.get("itinerary"):
        return {"active_refinement_target": "new_trip"}

    instruction = (state.get("refinement_instruction") or "").lower()
    if any(k in instruction for k in ("stop", "city", "night", "add ", "remove ")):
        return {"active_refinement_target": "intake"}
    if any(k in instruction for k in ("date", "reschedule", "month", "week")):
        return {"active_refinement_target": "weather"}
    if any(k in instruction for k in ("flight", "train", "bus", "transport")):
        return {"active_refinement_target": "transport"}
    if any(k in instruction for k in ("hotel", "airbnb", "stay", "hostel", "neighborhood")):
        return {"active_refinement_target": "stays"}
    return {"active_refinement_target": "itinerary"}
