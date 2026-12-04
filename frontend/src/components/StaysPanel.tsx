"use client";

import { useState } from "react";
import type { StayOption, TripStop } from "@/types/trip";

interface StaysPanelProps {
  stops: TripStop[];
  staysByStop: Record<string, StayOption[]>;
}

export function StaysPanel({ stops, staysByStop }: StaysPanelProps) {
  const [filter, setFilter] = useState<"all" | "hotel" | "airbnb">("all");

  if (!stops.length) {
    return (
      <p className="text-sm text-stone-500">
        Hotel and vacation rental availability will appear here.
      </p>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex gap-2">
        {(
          [
            ["all", "All Stays"],
            ["hotel", "Hotels"],
            ["airbnb", "Airbnb & Rentals"],
          ] as const
        ).map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setFilter(key)}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
              filter === key
                ? "bg-teal-800 text-white"
                : "bg-stone-100 text-stone-700 hover:bg-stone-200"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {stops.map((stop) => {
        const allOptions = staysByStop[String(stop.stop_index)] || [];
        const options = allOptions.filter(
          (s) => filter === "all" || s.stay_type === filter
        );
        return (
          <div
            key={stop.stop_index}
            className="rounded-xl border border-stone-200 bg-white p-4"
          >
            <h4 className="font-semibold text-slate-900">
              {stop.city} ({stop.arrival_date} → {stop.departure_date} ·{" "}
              {stop.nights} nights)
            </h4>
            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              {options.map((stay, idx) => (
                <div
                  key={idx}
                  className="flex flex-col justify-between rounded-lg border border-stone-200 p-3.5"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <span className="text-sm font-medium text-slate-900">
                        {stay.name}
                      </span>
                      <span
                        className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-medium ${
                          stay.availability_status === "available_live"
                            ? "bg-teal-50 text-teal-800 ring-1 ring-teal-200"
                            : "bg-stone-100 text-stone-600"
                        }`}
                      >
                        {stay.availability_status === "available_live"
                          ? "Live Availability"
                          : "Check Availability"}
                      </span>
                    </div>
                    <div className="mt-1 flex flex-wrap items-center gap-2 text-[11px] text-stone-500">
                      <span className="uppercase">{stay.stay_type}</span>
                      {stay.neighborhood && <span>· {stay.neighborhood}</span>}
                      {stay.rating != null && <span>· ★ {stay.rating}</span>}
                    </div>
                    {(stay.nightly_rate != null ||
                      stay.total_estimated_cost != null) && (
                      <div className="mt-2 text-xs font-semibold text-slate-800">
                        {stay.nightly_rate != null
                          ? `~${stay.nightly_rate.toLocaleString()} ${stay.currency}/night`
                          : ""}
                        {stay.total_estimated_cost != null
                          ? ` (${stay.total_estimated_cost.toLocaleString()} ${stay.currency} est. total)`
                          : ""}
                      </div>
                    )}
                    <p className="mt-1.5 text-xs text-stone-600">
                      {stay.why_recommended}
                    </p>
                  </div>
                  {stay.booking_url && (
                    <a
                      href={stay.booking_url}
                      target="_blank"
                      rel="noreferrer"
                      className="mt-3 inline-block rounded-lg bg-teal-800 px-3 py-1.5 text-center text-xs font-medium text-white hover:bg-teal-900"
                    >
                      Check Dates & Book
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
