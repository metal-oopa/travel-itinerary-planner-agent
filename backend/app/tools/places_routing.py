"""Places, POIs, and routing tools (Haversine backbone + 5s best-effort OSM/Geoapify/OSRM)."""

from __future__ import annotations

import logging
import math
from typing import Any

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
OSRM_URL = "https://router.project-osrm.org/route/v1/driving"
GEOAPIFY_PLACES_URL = "https://api.geoapify.com/v2/places"


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two coordinates."""
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


async def fetch_city_pois(
    lat: float,
    lon: float,
    *,
    radius_m: int = 5000,
    limit: int = 15,
    timeout: float = 5.0,
) -> list[dict[str, Any]]:
    """Fetch POIs via Geoapify (if key set) or best-effort Overpass API (5s timeout)."""
    settings = get_settings()
    if settings.geoapify_api_key:
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.get(
                    GEOAPIFY_PLACES_URL,
                    params={
                        "categories": "tourism.sights,entertainment.museum,catering.restaurant",
                        "filter": f"circle:{lon},{lat},{radius_m}",
                        "limit": limit,
                        "apiKey": settings.geoapify_api_key,
                    },
                )
                resp.raise_for_status()
                features = resp.json().get("features") or []
                return [
                    {
                        "name": (f.get("properties") or {}).get("name"),
                        "category": ",".join((f.get("properties") or {}).get("categories", [])[:2]),
                        "lat": (f.get("geometry") or {}).get("coordinates", [None, None])[1],
                        "lon": (f.get("geometry") or {}).get("coordinates", [None, None])[0],
                    }
                    for f in features
                    if (f.get("properties") or {}).get("name")
                ]
        except Exception as exc:
            logger.warning("Geoapify POI fetch failed: %s", exc)

    query = (
        f"[out:json][timeout:4];("
        f'node["tourism"~"attraction|museum|gallery|viewpoint"](around:{radius_m},{lat},{lon});'
        f'node["historic"](around:{radius_m},{lat},{lon});'
        f");out body {limit};"
    )
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(OVERPASS_URL, data={"data": query})
            resp.raise_for_status()
            elements = resp.json().get("elements") or []
            return [
                {
                    "name": (el.get("tags") or {}).get("name"),
                    "category": (el.get("tags") or {}).get("tourism")
                    or (el.get("tags") or {}).get("historic")
                    or "attraction",
                    "lat": el.get("lat"),
                    "lon": el.get("lon"),
                }
                for el in elements
                if (el.get("tags") or {}).get("name")
            ]
    except Exception as exc:
        logger.warning("Overpass POI fetch skipped/timed out: %s", exc)
        return []


async def estimate_route_minutes(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
    *,
    timeout: float = 5.0,
) -> tuple[float, int]:
    """Return (distance_km, estimated_minutes) via OSRM with Haversine fallback."""
    dist_km = round(haversine_km(lat1, lon1, lat2, lon2), 2)
    try:
        url = f"{OSRM_URL}/{lon1},{lat1};{lon2},{lat2}"
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.get(url, params={"overview": "false"})
            resp.raise_for_status()
            routes = resp.json().get("routes") or []
            if routes:
                r0 = routes[0]
                return (
                    round(float(r0.get("distance", dist_km * 1000)) / 1000.0, 2),
                    max(1, round(float(r0.get("duration", 0)) / 60.0)),
                )
    except Exception:
        pass
    # Urban average speed fallback (~25 km/h)
    return dist_km, max(5, round((dist_km / 25.0) * 60))
