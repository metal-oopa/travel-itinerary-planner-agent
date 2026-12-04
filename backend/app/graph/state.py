"""Core TripState and Pydantic domain models for VoyageGraph."""

from __future__ import annotations

from typing import Annotated, Any, Literal
from typing_extensions import TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field


class TripPreferences(BaseModel):
    origin: str = ""
    destinations: list[str] = Field(default_factory=list)
    round_trip: bool = True
    start_date: str = ""
    end_date: str = ""
    duration_days: int | None = None
    dates_flexible: bool = False
    travelers_count: int = 1
    budget_amount: float = 0.0
    budget_currency: str = "USD"
    budget_tier: Literal["budget", "mid-range", "luxury"] = "mid-range"
    transport_preferences: list[Literal["flight", "train", "bus", "any"]] = Field(
        default_factory=lambda: ["any"]
    )
    stay_preferences: list[Literal["hotel", "airbnb", "hostel", "any"]] = Field(
        default_factory=lambda: ["any"]
    )
    interests: list[str] = Field(default_factory=list)
    pace: Literal["relaxed", "balanced", "packed"] = "balanced"
    nationality: str | None = None
    dietary_notes: str | None = None
    mobility_notes: str | None = None
    custom_requirements: list[str] = Field(default_factory=list)


class GeoPoint(BaseModel):
    city: str
    lat: float
    lon: float
    country: str = ""
    currency: str = "USD"
    timezone: str = "UTC"


class WeatherDay(BaseModel):
    date: str
    temp_min_c: float | None = None
    temp_max_c: float | None = None
    precipitation_mm: float = 0.0
    weather_code: int | None = None
    condition: str = ""
    wind_max_kmh: float | None = None
    sunrise: str | None = None
    sunset: str | None = None


class WeatherAssessment(BaseModel):
    source: Literal["forecast", "archive", "unavailable"] = "forecast"
    severity: Literal["good", "moderate_caution", "bad"] = "good"
    summary: str = ""
    days: list[WeatherDay] = Field(default_factory=list)


class TripStop(BaseModel):
    stop_index: int
    city: str
    arrival_date: str
    departure_date: str
    nights: int
    geo: GeoPoint | None = None
    weather: WeatherAssessment | None = None


class AlternativeDateWindow(BaseModel):
    start_date: str
    end_date: str
    score: float = 0.0
    weather_summary: str = ""


class WeatherOverview(BaseModel):
    overall_severity: Literal["good", "moderate_caution", "bad"] = "good"
    alternative_windows: list[AlternativeDateWindow] = Field(default_factory=list)
    weather_decision: Literal["pending", "rescheduled", "approved_anyway"] = "pending"


class TransportOption(BaseModel):
    mode: Literal["flight", "train", "bus"]
    operator: str = ""
    route_summary: str = ""
    departure_time: str = ""
    arrival_time: str = ""
    duration: str = ""
    stops: int = 0
    estimated_price: float | None = None
    currency: str = "USD"
    data_source: Literal["live_search", "estimated_link"] = "estimated_link"
    booking_url: str = ""
    notes: str = ""


class TransportLeg(BaseModel):
    leg_index: int
    from_city: str
    to_city: str
    departure_date: str
    distance_km: float = 0.0
    options: list[TransportOption] = Field(default_factory=list)


class StayOption(BaseModel):
    stay_type: Literal["hotel", "airbnb", "hostel"]
    name: str
    neighborhood: str = ""
    availability_status: str = "check_link"
    nightly_rate: float | None = None
    total_estimated_cost: float | None = None
    currency: str = "USD"
    rating: float | None = None
    amenities: list[str] = Field(default_factory=list)
    booking_url: str = ""
    lat: float | None = None
    lon: float | None = None
    why_recommended: str = ""


class AttractionCandidate(BaseModel):
    name: str
    category: str = ""
    lat: float | None = None
    lon: float | None = None
    indoor: bool = False
    best_time_of_day: Literal["morning", "afternoon", "evening", "any"] = "any"
    closed_weekdays: list[str] = Field(default_factory=list)
    seasonal_note: str = ""
    estimated_cost: float = 0.0
    booking_needed: bool = False


class StopLogistics(BaseModel):
    local_transit: str = ""
    local_events: list[str] = Field(default_factory=list)
    tips: list[str] = Field(default_factory=list)


class ActivityStop(BaseModel):
    time_slot: Literal["Morning", "Afternoon", "Evening"]
    title: str
    category: str = ""
    description: str = ""
    lat: float | None = None
    lon: float | None = None
    transit_from_prev: str = ""
    estimated_cost: float = 0.0
    indoor: bool = False
    indoor_backup_alternative: str | None = None
    booking_url: str | None = None


class DayPlan(BaseModel):
    day_number: int
    date: str
    weekday: str
    stop_city: str
    theme: str = ""
    weather_note: str = ""
    stops: list[ActivityStop] = Field(default_factory=list)


class BudgetBreakdown(BaseModel):
    currency: str = "USD"
    transport_total: float = 0.0
    stays_total: float = 0.0
    food_total: float = 0.0
    activities_total: float = 0.0
    local_transit_and_misc: float = 0.0
    grand_total: float = 0.0
    within_budget: bool = True
    budget_notes: str = ""


class PackingItem(BaseModel):
    category: Literal["Documents", "Clothing", "Weather Gear", "Tech & Health"]
    item: str
    essential: bool = True


class TripLogisticsBrief(BaseModel):
    fx_notes: list[str] = Field(default_factory=list)
    visa_entry_summary: str = ""
    sim_connectivity: str = ""
    power_plugs: str = ""
    tipping_and_etiquette: str = ""
    safety_and_emergency: str = ""
    packing_checklist: list[PackingItem] = Field(default_factory=list)


class TripState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    user_prompt: str
    preferences: TripPreferences
    origin_geo: GeoPoint | None
    stops: list[TripStop]
    fx_rates: dict[str, float]
    weather_overview: WeatherOverview
    transport_legs: list[TransportLeg]
    stays_by_stop: dict[int, list[StayOption]]
    attractions_by_stop: dict[int, list[AttractionCandidate]]
    logistics_by_stop: dict[int, StopLogistics]
    itinerary: list[DayPlan]
    budget: BudgetBreakdown
    trip_logistics: TripLogisticsBrief
    validation_issues: list[str]
    validation_warnings: list[str]
    validation_attempts: int
    active_refinement_target: str | None
    refinement_instruction: str | None
    byok_keys: dict[str, Any]
