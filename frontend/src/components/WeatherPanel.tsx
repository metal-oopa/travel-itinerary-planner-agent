"use client";

import type { TripStop } from "@/types/trip";

interface WeatherPanelProps {
  stops: TripStop[];
}

export function WeatherPanel({ stops }: WeatherPanelProps) {
  if (!stops.length) {
    return (
      <p className="text-sm text-stone-500">
        Weather forecasts and climate windows will appear once stops are resolved.
      </p>
    );
  }

  return (
    <div className="space-y-4">
      {stops.map((stop) => (
        <div
          key={stop.stop_index}
          className="rounded-xl border border-stone-200 bg-white p-4"
        >
          <div className="flex items-center justify-between">
            <div>
              <h4 className="font-semibold text-slate-900">{stop.city}</h4>
              <p className="text-xs text-stone-500">
                {stop.arrival_date} → {stop.departure_date} ({stop.nights} nights)
              </p>
            </div>
            {stop.weather && (
              <span
                className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                  stop.weather.severity === "bad"
                    ? "bg-amber-100 text-amber-900"
                    : stop.weather.severity === "moderate_caution"
                      ? "bg-yellow-50 text-yellow-800"
                      : "bg-teal-50 text-teal-800"
                }`}
              >
                {stop.weather.source} · {stop.weather.severity}
              </span>
            )}
          </div>
          {stop.weather?.summary && (
            <p className="mt-2 text-sm text-stone-600">{stop.weather.summary}</p>
          )}
        </div>
      ))}
    </div>
  );
}
