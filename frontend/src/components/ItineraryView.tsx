"use client";

import type { DayPlan } from "@/types/trip";

interface ItineraryViewProps {
  itinerary: DayPlan[];
  selectedDay: number;
  onSelectDay: (dayNumber: number) => void;
}

export function ItineraryView({
  itinerary,
  selectedDay,
  onSelectDay,
}: ItineraryViewProps) {
  if (!itinerary.length) {
    return (
      <div className="rounded-xl border border-dashed border-stone-300 bg-white/70 p-8 text-center text-sm text-stone-500">
        Submit a trip prompt on the left to generate your day-by-day itinerary.
      </div>
    );
  }

  const activeDay =
    itinerary.find((d) => d.day_number === selectedDay) || itinerary[0];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        {itinerary.map((day) => (
          <button
            key={day.day_number}
            type="button"
            onClick={() => onSelectDay(day.day_number)}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
              activeDay.day_number === day.day_number
                ? "bg-teal-800 text-white"
                : "bg-white text-stone-700 ring-1 ring-stone-200 hover:bg-stone-50"
            }`}
          >
            Day {day.day_number} · {day.stop_city}
          </button>
        ))}
      </div>

      <div className="rounded-xl border border-stone-200 bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-stone-100 pb-3">
          <div>
            <h3 className="text-base font-semibold text-slate-900">
              Day {activeDay.day_number}: {activeDay.theme}
            </h3>
            <p className="text-xs text-stone-500">
              {activeDay.date} ({activeDay.weekday}) · {activeDay.stop_city}
            </p>
          </div>
          {activeDay.weather_note && (
            <span className="rounded-full bg-stone-100 px-3 py-1 text-xs text-stone-600">
              {activeDay.weather_note}
            </span>
          )}
        </div>

        <div className="mt-4 space-y-3">
          {activeDay.stops.map((stop, idx) => (
            <div
              key={idx}
              className="rounded-lg border border-stone-100 bg-stone-50/70 p-3"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wide text-teal-800">
                  {stop.time_slot}
                </span>
                <span className="text-xs text-stone-500">
                  {stop.indoor ? "Indoor" : "Outdoor"}
                </span>
              </div>
              <div className="mt-1 font-medium text-slate-900">{stop.title}</div>
              {stop.description && (
                <p className="mt-1 text-xs text-stone-600">{stop.description}</p>
              )}
              {stop.indoor_backup_alternative && (
                <p className="mt-1.5 text-xs text-amber-800">
                  Rain backup: {stop.indoor_backup_alternative}
                </p>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
