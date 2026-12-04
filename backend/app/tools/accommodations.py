"""Accommodations tools: SerpApi Google Hotels, neighborhood search, and deep links."""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import urlencode

import httpx

from app.config import get_settings
from app.graph.state import StayOption
from app.tools.search import web_search

logger = logging.getLogger(__name__)
SERPAPI_URL = "https://serpapi.com/search.json"


def build_booking_url(
    city: str,
    checkin: str,
    checkout: str,
    *,
    adults: int = 1,
) -> str:
    """Build a pre-filled Booking.com availability search URL."""
    params = urlencode(
        {
            "ss": city,
            "checkin": checkin,
            "checkout": checkout,
            "group_adults": max(1, adults),
            "no_rooms": 1,
        }
    )
    return f"https://www.booking.com/searchresults.html?{params}"


def build_airbnb_url(
    city: str,
    checkin: str,
    checkout: str,
    *,
    adults: int = 1,
) -> str:
    """Build a pre-filled Airbnb availability search URL."""
    params = urlencode(
        {
            "query": city,
            "checkin": checkin,
            "checkout": checkout,
            "adults": max(1, adults),
        }
    )
    return f"https://www.airbnb.com/s/{city.replace(' ', '-')}/homes?{params}"


async def search_serpapi_hotels(
    city: str,
    checkin: str,
    checkout: str,
    *,
    adults: int = 1,
    currency: str = "USD",
    serpapi_api_key: str | None = None,
    timeout: float = 12.0,
) -> list[StayOption]:
    """Query SerpApi Google Hotels for live availability, nightly/total rates, and links."""
    settings = get_settings()
    key = serpapi_api_key or settings.serpapi_api_key
    if not key:
        return []

    params: dict[str, Any] = {
        "engine": "google_hotels",
        "q": f"Hotels in {city}",
        "check_in_date": checkin,
        "check_out_date": checkout,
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
        logger.warning("SerpApi google_hotels failed for %s: %s", city, exc)
        return []

    fallback_booking = build_booking_url(city, checkin, checkout, adults=adults)
    options: list[StayOption] = []
    for prop in (data.get("properties") or [])[:5]:
        rate_info = prop.get("rate_per_night") or {}
        total_info = prop.get("total_rate") or {}
        gps = prop.get("gps_coordinates") or {}
        stay_type = "airbnb" if "vacation" in str(prop.get("type", "")).lower() else "hotel"
        options.append(
            StayOption(
                stay_type=stay_type,  # type: ignore[arg-type]
                name=prop.get("name", f"{city} Stay"),
                neighborhood=prop.get("neighborhood", city),
                availability_status="available_live",
                nightly_rate=rate_info.get("extracted_lowest"),
                total_estimated_cost=total_info.get("extracted_lowest"),
                currency=currency,
                rating=prop.get("overall_rating"),
                amenities=(prop.get("amenities") or [])[:5],
                booking_url=prop.get("link") or fallback_booking,
                lat=gps.get("latitude"),
                lon=gps.get("longitude"),
                why_recommended=prop.get("description") or "Live availability via Google Hotels",
            )
        )
    return options


async def search_neighborhood_stays(
    city: str,
    budget_tier: str,
    *,
    tavily_api_key: str | None = None,
) -> list[dict[str, Any]]:
    """Search best neighborhoods and stay areas via Tavily/DDG."""
    query = f"best neighborhoods to stay in {city} {budget_tier} hotels airbnb areas"
    return await web_search(query, max_results=4, tavily_api_key=tavily_api_key)
