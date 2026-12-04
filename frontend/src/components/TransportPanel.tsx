"use client";

import { useState } from "react";
import type { TransportLeg } from "@/types/trip";

interface TransportPanelProps {
  legs: TransportLeg[];
}

export function TransportPanel({ legs }: TransportPanelProps) {
  const [filter, setFilter] = useState<"all" | "flight" | "train" | "bus">(
    "all"
  );

  if (!legs.length) {
    return (
      <p className="text-sm text-stone-500">
        Inter-city flights, trains, and bus options will appear here.
      </p>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex gap-2">
        {(["all", "flight", "train", "bus"] as const).map((mode) => (
          <button
            key={mode}
            type="button"
            onClick={() => setFilter(mode)}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium capitalize ${
              filter === mode
                ? "bg-teal-800 text-white"
                : "bg-stone-100 text-stone-700 hover:bg-stone-200"
            }`}
          >
            {mode}
          </button>
        ))}
      </div>

      {legs.map((leg) => {
        const options = leg.options.filter(
          (o) => filter === "all" || o.mode === filter
        );
        return (
          <div
            key={leg.leg_index}
            className="rounded-xl border border-stone-200 bg-white p-4"
          >
            <div className="mb-3 flex items-center justify-between">
              <h4 className="font-semibold text-slate-900">
                {leg.from_city} → {leg.to_city}
              </h4>
              <span className="text-xs text-stone-500">
                {leg.departure_date}
                {leg.distance_km > 0 ? ` · ${leg.distance_km} km` : ""}
              </span>
            </div>
            <div className="space-y-2">
              {options.length === 0 ? (
                <p className="text-xs text-stone-500">
                  No {filter} options for this leg.
                </p>
              ) : (
                options.map((opt, idx) => (
                  <div
                    key={idx}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-stone-100 bg-stone-50/70 px-3 py-2.5"
                  >
                    <div className="space-y-0.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded bg-stone-200 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-stone-700">
                          {opt.mode}
                        </span>
                        <span className="text-sm font-medium text-slate-900">
                          {opt.operator || opt.mode.toUpperCase()}
                        </span>
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${
                            opt.data_source === "live_search"
                              ? "bg-teal-50 text-teal-800 ring-1 ring-teal-200"
                              : "bg-stone-100 text-stone-600"
                          }`}
                        >
                          {opt.data_source === "live_search"
                            ? "Live Search"
                            : "Estimated + Link"}
                        </span>
                      </div>
                      <div className="text-xs text-stone-600">
                        {opt.route_summary}
                        {opt.duration ? ` · ${opt.duration}` : ""}
                        {opt.stops > 0 ? ` · ${opt.stops} stop(s)` : ""}
                      </div>
                      {(opt.departure_time || opt.notes) && (
                        <div className="text-[11px] text-stone-500">
                          {opt.departure_time && opt.arrival_time
                            ? `${opt.departure_time} → ${opt.arrival_time}`
                            : ""}
                          {opt.departure_time && opt.notes ? " · " : ""}
                          {opt.notes}
                        </div>
                      )}
                    </div>

                    <div className="flex items-center gap-3">
                      {opt.estimated_price != null && (
                        <span className="text-sm font-semibold text-slate-900">
                          {opt.estimated_price.toLocaleString()} {opt.currency}
                        </span>
                      )}
                      {opt.booking_url && (
                        <a
                          href={opt.booking_url}
                          target="_blank"
                          rel="noreferrer"
                          className="rounded-lg bg-teal-800 px-3 py-1.5 text-xs font-medium text-white hover:bg-teal-900"
                        >
                          Book / View
                        </a>
                      )}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
