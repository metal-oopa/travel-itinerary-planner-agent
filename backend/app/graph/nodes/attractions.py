"""Attractions specialist node (date/time/season-aware POIs)."""

from __future__ import annotations

from typing import Any

from app.graph.state import AttractionCandidate, TripState


async def attractions_node(state: TripState) -> dict[str, Any]:
    """Populate initial attraction candidates per stop (expanded in Phase 3)."""
    stops = state.get("stops") or []
    attractions_by_stop: dict[int, list[AttractionCandidate]] = {
        stop.stop_index: [] for stop in stops
    }
    return {"attractions_by_stop": attractions_by_stop}
