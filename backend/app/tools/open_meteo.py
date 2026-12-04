"""Open-Meteo geocoding, 16-day forecast, and historical archive weather client."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

import httpx

from app.graph.state import GeoPoint, WeatherAssessment, WeatherDay

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

SEVERE_WEATHER_CODES = {65, 67, 75, 82, 86, 95, 96, 99}


async def geocode_city(city: str, *, timeout: float = 8.0) -> GeoPoint | None:
    """Resolve a city name to coordinates, country, and timezone via Open-Meteo."""
    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.get(
            GEOCODING_URL,
            params={"name": city, "count": 1, "language": "en", "format": "json"},
        )
        resp.raise_for_status()
        data = resp.json()
    results = data.get("results") or []
    if not results:
        return None
    top = results[0]
    return GeoPoint(
        city=top.get("name", city),
        lat=float(top["latitude"]),
        lon=float(top["longitude"]),
        country=top.get("country", ""),
        timezone=top.get("timezone", "UTC"),
    )


def classify_weather_severity(days: list[WeatherDay]) -> tuple[str, str]:
    """Classify overall weather severity across a stop's days."""
    if not days:
        return "good", "Weather data unavailable; proceeding with standard planning."

    bad_days = 0
    caution_days = 0
    for d in days:
        is_storm = d.weather_code in SEVERE_WEATHER_CODES
        is_heavy_rain = d.precipitation_mm >= 10.0
        is_extreme_heat = (d.temp_max_c or 0.0) >= 39.0
        is_high_wind = (d.wind_max_kmh or 0.0) >= 55.0
        if is_storm or is_heavy_rain or is_extreme_heat or is_high_wind:
            bad_days += 1
        elif d.precipitation_mm >= 3.0:
            caution_days += 1

    ratio = bad_days / len(days)
    if ratio > 0.4 or bad_days >= 3:
        return "bad", f"{bad_days} of {len(days)} days show severe rain, storm, or heat risk."
    if bad_days > 0 or caution_days / len(days) > 0.4:
        return "moderate_caution", f"Mixed conditions expected ({caution_days + bad_days} wet/windy days)."
    return "good", "Generally favorable weather expected for your travel dates."


async def fetch_stop_weather(
    geo: GeoPoint,
    arrival_date: str,
    departure_date: str,
    *,
    timeout: float = 10.0,
) -> WeatherAssessment:
    """Fetch Open-Meteo forecast (<=16 days) or multi-year archive (>16 days)."""
    today = date.today()
    start = datetime.strptime(arrival_date, "%Y-%m-%d").date()
    end = datetime.strptime(departure_date, "%Y-%m-%d").date()
    days_ahead = (end - today).days

    if 0 <= days_ahead <= 16 and start >= today:
        params: dict[str, Any] = {
            "latitude": geo.lat,
            "longitude": geo.lon,
            "start_date": arrival_date,
            "end_date": departure_date,
            "daily": (
                "weather_code,temperature_2m_max,temperature_2m_min,"
                "precipitation_sum,wind_speed_10m_max,sunrise,sunset"
            ),
            "timezone": geo.timezone or "auto",
        }
        url = FORECAST_URL
        source = "forecast"
    else:
        # Use previous year's matching calendar window as baseline climate estimate
        shift_year = start.year - 1 if start >= today else start.year
        hist_start = start.replace(year=shift_year)
        hist_end = hist_start + timedelta(days=(end - start).days)
        params = {
            "latitude": geo.lat,
            "longitude": geo.lon,
            "start_date": hist_start.isoformat(),
            "end_date": hist_end.isoformat(),
            "daily": (
                "weather_code,temperature_2m_max,temperature_2m_min,"
                "precipitation_sum,wind_speed_10m_max,sunrise,sunset"
            ),
            "timezone": geo.timezone or "auto",
        }
        url = ARCHIVE_URL
        source = "archive"

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
    except Exception:
        return WeatherAssessment(
            source="unavailable",
            severity="good",
            summary="Could not reach Open-Meteo; proceeding with standard planning.",
        )

    daily = data.get("daily") or {}
    dates = daily.get("time") or []
    t_max = daily.get("temperature_2m_max") or []
    t_min = daily.get("temperature_2m_min") or []
    precip = daily.get("precipitation_sum") or []
    codes = daily.get("weather_code") or []
    winds = daily.get("wind_speed_10m_max") or []
    sunrises = daily.get("sunrise") or []
    sunsets = daily.get("sunset") or []

    days: list[WeatherDay] = []
    for idx, _ in enumerate(dates):
        target_date = (start + timedelta(days=idx)).isoformat()
        days.append(
            WeatherDay(
                date=target_date,
                temp_min_c=t_min[idx] if idx < len(t_min) else None,
                temp_max_c=t_max[idx] if idx < len(t_max) else None,
                precipitation_mm=float(precip[idx] or 0.0) if idx < len(precip) else 0.0,
                weather_code=codes[idx] if idx < len(codes) else None,
                wind_max_kmh=winds[idx] if idx < len(winds) else None,
                sunrise=sunrises[idx] if idx < len(sunrises) else None,
                sunset=sunsets[idx] if idx < len(sunsets) else None,
            )
        )

    severity, summary = classify_weather_severity(days)
    return WeatherAssessment(
        source=source,  # type: ignore[arg-type]
        severity=severity,  # type: ignore[arg-type]
        summary=summary,
        days=days,
    )
