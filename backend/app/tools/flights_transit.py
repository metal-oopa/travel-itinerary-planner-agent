"""Flights, trains, buses search helpers (SerpApi, Tavily/DDG) and deep links."""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import quote_plus

import httpx

from app.config import get_settings
from app.graph.state import TransportOption
from app.tools.search import web_search

logger = logging.getLogger(__name__)
SERPAPI_URL = "https://serpapi.com/search.json"


def build_google_flights_url(
    origin: str,
    destination: str,
    departure_date: str,
    *,
    return_date: str | None = None,
    travelers: int = 1,
) -> str:
    """Build a pre-filled Google Flights search URL."""
    query = f"Flights from {origin} to {destination} on {departure_date}"
    if return_date:
        query += f" returning {return_date}"
    if travelers > 1:
        query += f" for {travelers} adults"
    return f"https://www.google.com/travel/flights?q={quote_plus(query)}"


def build_rome2rio_url(origin: str, destination: str) -> str:
    """Build a deterministic Rome2Rio multi-modal route comparison URL."""
    o = quote_plus(origin.strip())
    d = quote_plus(destination.strip())
    return f"https://www.rome2rio.com/map/{o}/{d}"


async def search_serpapi_flights(
    origin: str,
    destination: str,
    departure_date: str,
    *,
    adults: int = 1,
    currency: str = "USD",
    serpapi_api_key: str | None = None,
    timeout: float = 12.0,
) -> list[TransportOption]:
    """Query SerpApi Google Flights when SERPAPI_API_KEY is available."""
    settings = get_settings()
    key = serpapi_api_key or settings.serpapi_api_key
    if not key:
        return []

    params: dict[str, Any] = {
        "engine": "google_flights",
        "departure_id": origin,
        "arrival_id": destination,
        "outbound_date": departure_date,
        "type": 2,
        "adults": max(1, adults),
        "currency": currency,
        "hl": "en",
        "api_key": key,
    }
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.get(SERPAPI_URL, params=params)
            resp.raise_for_status()
            data = resp.json()
    except Exception as exc:
        logger.warning("SerpApi google_flights failed (%s -> %s): %s", origin, destination, exc)
        return []

    fallback_url = (
        (data.get("search_metadata") or {}).get("google_flights_url")
        or build_google_flights_url(origin, destination, departure_date, travelers=adults)
    )
    raw_flights = (data.get("best_flights") or [])[:3] + (data.get("other_flights") or [])[:2]
    options: list[TransportOption] = []

    for item in raw_flights:
        segments = item.get("flights") or []
        if not segments:
            continue
        first_seg = segments[0]
        last_seg = segments[-1]
        airline = first_seg.get("airline") or "Airline"
        dep_time = (first_seg.get("departure_airport") or {}).get("time", "")
        arr_time = (last_seg.get("arrival_airport") or {}).get("time", "")
        total_min = int(item.get("total_duration") or 0)
        dur_str = f"{total_min // 60}h {total_min % 60}m" if total_min else ""
        price = item.get("price")

        options.append(
            TransportOption(
                mode="flight",
                operator=airline,
                route_summary=f"{origin} -> {destination}",
                departure_time=dep_time,
                arrival_time=arr_time,
                duration=dur_str,
                stops=max(0, len(segments) - 1),
                estimated_price=float(price) if price is not None else None,
                currency=currency,
                data_source="live_search",
                booking_url=fallback_url,
                notes=f"{len(segments)} segment(s)",
            )
        )
    return options


async def search_transport_snippets(
    origin: str,
    destination: str,
    departure_date: str,
    *,
    include_overland: bool,
    tavily_api_key: str | None = None,
) -> list[dict[str, Any]]:
    """Search flight routes and (when overland-feasible) rail/bus operators via Tavily/DDG."""
    queries = [f"flights from {origin} to {destination} airlines duration average price"]
    if include_overland:
        queries.append(
            f"train and bus from {origin} to {destination} {departure_date} operator price duration"
        )
    snippets: list[dict[str, Any]] = []
    for q in queries:
        results = await web_search(q, max_results=4, tavily_api_key=tavily_api_key)
        snippets.extend(results)
    return snippets
