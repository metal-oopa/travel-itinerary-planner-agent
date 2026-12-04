export interface TripPreferences {
  origin: string;
  destinations: string[];
  round_trip: boolean;
  start_date: string;
  end_date: string;
  duration_days?: number | null;
  dates_flexible?: boolean;
  travelers_count: number;
  budget_amount: number;
  budget_currency: string;
  budget_tier: "budget" | "mid-range" | "luxury";
  transport_preferences: Array<"flight" | "train" | "bus" | "any">;
  stay_preferences: Array<"hotel" | "airbnb" | "hostel" | "any">;
  interests: string[];
  pace: "relaxed" | "balanced" | "packed";
  nationality?: string | null;
  dietary_notes?: string | null;
  mobility_notes?: string | null;
  custom_requirements?: string[];
}

export interface GeoPoint {
  city: string;
  lat: number;
  lon: number;
  country: string;
  currency: string;
  timezone: string;
}

export interface WeatherDay {
  date: string;
  temp_min_c?: number | null;
  temp_max_c?: number | null;
  precipitation_mm: number;
  weather_code?: number | null;
  condition: string;
  wind_max_kmh?: number | null;
  sunrise?: string | null;
  sunset?: string | null;
}

export interface WeatherAssessment {
  source: "forecast" | "archive" | "unavailable";
  severity: "good" | "moderate_caution" | "bad";
  summary: string;
  days: WeatherDay[];
}

export interface TripStop {
  stop_index: number;
  city: string;
  arrival_date: string;
  departure_date: string;
  nights: number;
  geo?: GeoPoint | null;
  weather?: WeatherAssessment | null;
}

export interface AlternativeDateWindow {
  start_date: string;
  end_date: string;
  score: number;
  weather_summary: string;
}

export interface WeatherOverview {
  overall_severity: "good" | "moderate_caution" | "bad";
  alternative_windows: AlternativeDateWindow[];
  weather_decision: "pending" | "rescheduled" | "approved_anyway";
}

export interface TransportOption {
  mode: "flight" | "train" | "bus";
  operator: string;
  route_summary: string;
  departure_time: string;
  arrival_time: string;
  duration: string;
  stops: number;
  estimated_price?: number | null;
  currency: string;
  data_source: "live_search" | "estimated_link";
  booking_url: string;
  notes: string;
}

export interface TransportLeg {
  leg_index: number;
  from_city: string;
  to_city: string;
  departure_date: string;
  distance_km: number;
  options: TransportOption[];
}

export interface StayOption {
  stay_type: "hotel" | "airbnb" | "hostel";
  name: string;
  neighborhood: string;
  availability_status: string;
  nightly_rate?: number | null;
  total_estimated_cost?: number | null;
  currency: string;
  rating?: number | null;
  amenities: string[];
  booking_url: string;
  lat?: number | null;
  lon?: number | null;
  why_recommended: string;
}

export interface ActivityStop {
  time_slot: "Morning" | "Afternoon" | "Evening";
  title: string;
  category: string;
  description: string;
  lat?: number | null;
  lon?: number | null;
  transit_from_prev: string;
  estimated_cost: number;
  indoor: boolean;
  indoor_backup_alternative?: string | null;
  booking_url?: string | null;
}

export interface DayPlan {
  day_number: number;
  date: string;
  weekday: string;
  stop_city: string;
  theme: string;
  weather_note: string;
  stops: ActivityStop[];
}

export interface BudgetBreakdown {
  currency: string;
  transport_total: number;
  stays_total: number;
  food_total: number;
  activities_total: number;
  local_transit_and_misc: number;
  grand_total: number;
  within_budget: boolean;
  budget_notes: string;
}

export interface PackingItem {
  category: "Documents" | "Clothing" | "Weather Gear" | "Tech & Health";
  item: string;
  essential: boolean;
}

export interface TripLogisticsBrief {
  fx_notes: string[];
  visa_entry_summary: string;
  sim_connectivity: string;
  power_plugs: string;
  tipping_and_etiquette: string;
  safety_and_emergency: string;
  packing_checklist: PackingItem[];
}

export interface TripState {
  user_prompt?: string;
  preferences?: TripPreferences;
  origin_geo?: GeoPoint | null;
  stops?: TripStop[];
  fx_rates?: Record<string, number>;
  weather_overview?: WeatherOverview;
  transport_legs?: TransportLeg[];
  stays_by_stop?: Record<string, StayOption[]>;
  itinerary?: DayPlan[];
  budget?: BudgetBreakdown;
  trip_logistics?: TripLogisticsBrief;
  validation_warnings?: string[];
}

export interface InterruptPayload {
  type: "clarification" | "weather_advisory";
  missing_fields?: string[];
  proposed_stops?: TripStop[];
  questions?: string[];
  severity?: string;
  summary?: string;
  suggested_dates?: AlternativeDateWindow[];
  message?: string;
  extracted_so_far?: Partial<TripPreferences>;
}

export interface UserProfile {
  id: string;
  email: string;
  username: string;
}

export interface SavedTripSummary {
  thread_id: string;
  title: string;
  destination_summary: string;
  dates_summary: string;
  updated_at: string;
}
