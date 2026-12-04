"""Open-Meteo geocoding, 16-day forecast, historical archive, and date-shift scan."""

from __future__ import annotations

import asyncio
from datetime import date, datetime, timedelta
from typing import Any

import httpx

from app.graph.state import (
    AlternativeDateWindow,
    GeoPoint,
    TripStop,
    WeatherAssessment,
    WeatherDay,
)

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

SEVERE_WEATHER_CODES = {65, 67, 75, 82, 86, 95, 96, 99}

COUNTRY_CURRENCY: dict[str, str] = {
    "US": "USD",
    "GB": "GBP",
    "JP": "JPY",
    "IN": "INR",
    "CA": "CAD",
    "AU": "AUD",
    "CH": "CHF",
    "CN": "CNY",
    "KR": "KRW",
    "SG": "SGD",
    "TH": "THB",
    "MY": "MYR",
    "ID": "IDR",
    "VN": "VND",
    "AE": "AED",
    "TR": "TRY",
    "MX": "MXN",
    "BR": "BRL",
    "ZA": "ZAR",
    "NZ": "NZD",
    "SE": "SEK",
    "NO": "NOK",
    "DK": "DKK",
    "PL": "PLN",
    "CZ": "CZK",
    "HU": "HUF",
    # Eurozone
    "FR": "EUR",
    "DE": "EUR",
    "IT": "EUR",
    "ES": "EUR",
    "PT": "EUR",
    "NL": "EUR",
    "BE": "EUR",
    "AT": "EUR",
    "GR": "EUR",
    "IE": "EUR",
    "FI": "EUR",
}


async def geocode_city(city: str, *, timeout: float = 8.0) -> GeoPoint | None:
    """Resolve a city name to coordinates, country, currency, and timezone."""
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
    cc = (top.get("country_code") or "").upper()
    return GeoPoint(
        city=top.get("name", city),
        lat=float(top["latitude"]),
        lon=float(top["longitude"]),
        country=top.get("country", ""),
        currency=COUNTRY_CURRENCY.get(cc, "USD"),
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
    """Fetch Open-Meteo forecast (<=16 days) or historical climate archive (>16 days)."""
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
        shift_year = start.year - 1 if start >= today else start.year
        hist_start = start.replace(year=shift_year)
        hist_end = hist_start + timedelta(days=max(0, (end - start).days))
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


def _score_assessment(assessment: WeatherAssessment) -> float:
    base = {"good": 1.0, "moderate_caution": 0.6, "bad": 0.1}.get(assessment.severity, 0.5)
    avg_precip = (
        sum(d.precipitation_mm for d in assessment.days) / len(assessment.days)
        if assessment.days
        else 0.0
    )
    return round(max(0.0, base - min(0.3, avg_precip * 0.015)), 2)


async def find_alternative_windows(
    stops: list[TripStop],
    trip_start: str,
    trip_end: str,
    *,
    offsets: tuple[int, ...] = (7, 14, -7, -14),
    limit: int = 3,
) -> list[AlternativeDateWindow]:
    """Scan nearby whole-trip windows across all stops for cleaner weather."""
    today = date.today()
    base_start = datetime.strptime(trip_start, "%Y-%m-%d").date()
    base_end = datetime.strptime(trip_end, "%Y-%m-%d").date()
    geo_stops = [s for s in stops if s.geo is not None]
    if not geo_stops:
        return []

    candidates: list[AlternativeDateWindow] = []
    for offset in offsets:
        cand_start = base_start + timedelta(days=offset)
        if cand_start < today:
            continue
        cand_end = base_end + timedelta(days=offset)

        tasks = []
        for s in geo_stops:
            s_arr = (datetime.strptime(s.arrival_date, "%Y-%m-%d").date() + timedelta(days=offset)).isoformat()
            s_dep = (datetime.strptime(s.departure_date, "%Y-%m-%d").date() + timedelta(days=offset)).isoformat()
            tasks.append(fetch_stop_weather(s.geo, s_arr, s_dep))  # type: ignore[arg-type]

        results = await asyncio.gather(*tasks)
        scores = [_score_assessment(r) for r in results]
        avg_score = round(sum(scores) / len(scores), 2)
        worst = "bad" if any(r.severity == "bad" for r in results) else (
            "moderate_caution" if any(r.severity == "moderate_caution" for r in results) else "good"
        )
        candidates.append(
            AlternativeDateWindow(
                start_date=cand_start.isoformat(),
                end_date=cand_end.isoformat(),
                score=avg_score,
                weather_summary=f"{worst.replace('_', ' ').title()} ({'+' if offset > 0 else ''}{offset} days)",
            )
        )

    candidates.sort(key=lambda w: w.score, reverse=True)
    return candidates[:limit]
