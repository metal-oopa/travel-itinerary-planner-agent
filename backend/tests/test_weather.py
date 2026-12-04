"""Tests for Open-Meteo forecast vs archive selection, severity, and stop shifting."""

from datetime import date, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from app.graph.nodes.weather import _shift_stops
from app.graph.state import GeoPoint, TripStop, WeatherAssessment, WeatherDay
from app.tools.open_meteo import (
    classify_weather_severity,
    fetch_stop_weather,
    find_alternative_windows,
)


def test_classify_weather_severity():
    good_days = [
        WeatherDay(date="2027-04-01", temp_max_c=22.0, precipitation_mm=0.0, weather_code=1),
        WeatherDay(date="2027-04-02", temp_max_c=23.0, precipitation_mm=1.0, weather_code=2),
    ]
    sev, _ = classify_weather_severity(good_days)
    assert sev == "good"

    bad_days = [
        WeatherDay(date="2027-04-01", temp_max_c=18.0, precipitation_mm=22.0, weather_code=65),
        WeatherDay(date="2027-04-02", temp_max_c=17.0, precipitation_mm=15.0, weather_code=95),
    ]
    sev_bad, _ = classify_weather_severity(bad_days)
    assert sev_bad == "bad"


async def test_fetch_stop_weather_forecast_vs_archive():
    geo = GeoPoint(city="Rome", lat=41.9, lon=12.5, country="Italy", currency="EUR", timezone="Europe/Rome")
    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = {
        "daily": {
            "time": ["2027-04-01", "2027-04-02"],
            "temperature_2m_max": [21.0, 22.0],
            "temperature_2m_min": [12.0, 13.0],
            "precipitation_sum": [0.0, 1.2],
            "weather_code": [1, 2],
            "wind_speed_10m_max": [12.0, 10.0],
            "sunrise": ["06:30", "06:28"],
            "sunset": ["19:30", "19:31"],
        }
    }
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value = mock_client
    mock_client.get = AsyncMock(return_value=mock_resp)

    with patch("app.tools.open_meteo.httpx.AsyncClient", return_value=mock_client):
        near_start = (date.today() + timedelta(days=2)).isoformat()
        near_end = (date.today() + timedelta(days=3)).isoformat()
        near = await fetch_stop_weather(geo, near_start, near_end)
        assert near.source == "forecast"

        far_start = (date.today() + timedelta(days=60)).isoformat()
        far_end = (date.today() + timedelta(days=61)).isoformat()
        far = await fetch_stop_weather(geo, far_start, far_end)
        assert far.source == "archive"


def test_shift_stops_preserves_durations():
    stops = [
        TripStop(stop_index=0, city="Tokyo", arrival_date="2027-04-01", departure_date="2027-04-05", nights=4),
        TripStop(stop_index=1, city="Kyoto", arrival_date="2027-04-05", departure_date="2027-04-08", nights=3),
    ]
    shifted = _shift_stops(stops, 7)
    assert shifted[0].arrival_date == "2027-04-08"
    assert shifted[0].departure_date == "2027-04-12"
    assert shifted[1].arrival_date == "2027-04-12"
    assert shifted[1].departure_date == "2027-04-15"


async def test_find_alternative_windows_ranks_better_weather():
    geo = GeoPoint(city="Tokyo", lat=35.6, lon=139.7, country="Japan", currency="JPY", timezone="Asia/Tokyo")
    stops = [
        TripStop(stop_index=0, city="Tokyo", arrival_date="2027-04-01", departure_date="2027-04-04", nights=3, geo=geo)
    ]

    async def fake_fetch(_geo, arr, _dep):
        if arr == "2027-04-08":
            return WeatherAssessment(source="archive", severity="good", summary="Clear", days=[])
        return WeatherAssessment(source="archive", severity="bad", summary="Rainy", days=[])

    with patch("app.tools.open_meteo.fetch_stop_weather", side_effect=fake_fetch):
        windows = await find_alternative_windows(stops, "2027-04-01", "2027-04-04")
        assert len(windows) >= 1
        assert windows[0].start_date == "2027-04-08"
        assert windows[0].score == 1.0
