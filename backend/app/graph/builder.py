"""Compiled LangGraph StateGraph wiring for VoyageGraph."""

from __future__ import annotations

from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph

from app.graph.nodes.attractions import attractions_node
from app.graph.nodes.intake import intake_node
from app.graph.nodes.itinerary import itinerary_node
from app.graph.nodes.logistics import logistics_node
from app.graph.nodes.router import router_node
from app.graph.nodes.stays import stays_node
from app.graph.nodes.transport import transport_node
from app.graph.nodes.validator import validator_node
from app.graph.nodes.weather import weather_node
from app.graph.state import TripState


def _route_after_router(state: TripState) -> str:
    target = state.get("active_refinement_target") or "new_trip"
    if target in ("new_trip", "intake"):
        return "intake"
    if target == "weather":
        return "weather"
    if target == "transport":
        return "transport"
    if target == "stays":
        return "stays"
    return "itinerary"


def _route_after_weather(state: TripState) -> str | list[str]:
    overview = state.get("weather_overview")
    if overview and overview.weather_decision == "rescheduled":
        return "weather"
    return ["transport", "stays", "attractions", "logistics"]


def _route_after_validator(state: TripState) -> str:
    issues = state.get("validation_issues") or []
    attempts = int(state.get("validation_attempts") or 0)
    if issues and attempts < 2:
        return "itinerary"
    return END


def build_trip_graph(checkpointer: BaseCheckpointSaver[Any] | None = None):
    """Build and compile the VoyageGraph StateGraph."""
    builder = StateGraph(TripState)

    builder.add_node("router", router_node)
    builder.add_node("intake", intake_node)
    builder.add_node("weather", weather_node)
    builder.add_node("transport", transport_node)
    builder.add_node("stays", stays_node)
    builder.add_node("attractions", attractions_node)
    builder.add_node("logistics", logistics_node)
    builder.add_node("itinerary", itinerary_node)
    builder.add_node("validator", validator_node)

    builder.add_edge(START, "router")
    builder.add_conditional_edges(
        "router",
        _route_after_router,
        {
            "intake": "intake",
            "weather": "weather",
            "transport": "transport",
            "stays": "stays",
            "itinerary": "itinerary",
        },
    )
    builder.add_edge("intake", "weather")
    builder.add_conditional_edges(
        "weather",
        _route_after_weather,
        ["weather", "transport", "stays", "attractions", "logistics"],
    )
    builder.add_edge("transport", "itinerary")
    builder.add_edge("stays", "itinerary")
    builder.add_edge("attractions", "itinerary")
    builder.add_edge("logistics", "itinerary")
    builder.add_edge("itinerary", "validator")
    builder.add_conditional_edges(
        "validator",
        _route_after_validator,
        {"itinerary": "itinerary", END: END},
    )

    return builder.compile(checkpointer=checkpointer)
