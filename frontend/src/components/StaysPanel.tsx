"use client";

import type { StayOption, TripStop } from "@/types/trip";

interface StaysPanelProps {
  stops: TripStop[];
  staysByStop: Record<string, StayOption[]>;
}

export function StaysPanel({ stops, staysByStop }: StaysPanelProps) {
  if (!stops.length) {
    return (
      <p className="text-sm text-stone-500">
        Hotel and vacation rental availability will appear here.
      </p>
    );
  }

  return (
    <div className="space-y-4">
      {stops.map((stop) => {
        const options = staysByStop[String(stop.stop_index)] || [];
        return (
          <div
            key={stop.stop_index}
            className="rounded-xl border border-stone-200 bg-white p-4"
          >
            <h4 className="font-semibold text-slate-900">
              {stop.city} ({stop.arrival_date} → {stop.departure_date})
            </h4>
            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              {options.map((stay, idx) => (
                <div
                  key={idx}
                  className="flex flex-col justify-between rounded-lg border border-stone-200 p-3"
                >
                  <div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium text-slate-900">
                        {stay.name}
                      </span>
                      <span className="rounded bg-stone-100 px-2 py-0.5 text-[11px] uppercase text-stone-600">
                        {stay.stay_type}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-stone-500">
                      {stay.why_recommended || stay.neighborhood}
                    </p>
                  </div>
                  {stay.booking_url && (
                    <a
                      href={stay.booking_url}
                      target="_blank"
                      rel="noreferrer"
                      className="mt-3 inline-block rounded-lg bg-teal-800 px-3 py-1.5 text-center text-xs font-medium text-white hover:bg-teal-900"
                    >
                      Check Availability
                    </a>
                  )}
                </div>
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}
