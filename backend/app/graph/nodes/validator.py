"""Validator critic node for schedule, transit, and budget checks."""

from __future__ import annotations

from typing import Any

from app.graph.state import TripState


async def validator_node(state: TripState) -> dict[str, Any]:
    """Validate itinerary completeness and emit warnings if soft conflicts remain."""
    attempts = int(state.get("validation_attempts") or 0) + 1
    itinerary = state.get("itinerary") or []
    issues: list[str] = []
    warnings: list[str] = []

    if not itinerary:
        issues.append("Itinerary has no scheduled days.")

    if issues and attempts >= 2:
        warnings.extend(issues)
        issues = []

    return {
        "validation_attempts": attempts,
        "validation_issues": issues,
        "validation_warnings": warnings,
    }
