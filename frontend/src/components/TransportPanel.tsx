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
                {leg.departure_date} · {leg.distance_km} km
              </span>
            </div>
            <div className="space-y-2">
              {options.map((opt, idx) => (
                <div
                  key={idx}
                  className="flex items-center justify-between rounded-lg border border-stone-100 bg-stone-50/70 px-3 py-2"
                >
                  <div>
                    <div className="text-sm font-medium text-slate-900">
                      {opt.operator || opt.mode.toUpperCase()}
                    </div>
                    <div className="text-xs text-stone-500">
                      {opt.route_summary}
                    </div>
                  </div>
                  {opt.booking_url && (
                    <a
                      href={opt.booking_url}
                      target="_blank"
                      rel="noreferrer"
                      className="rounded-lg bg-teal-800 px-3 py-1.5 text-xs font-medium text-white hover:bg-teal-900"
                    >
                      Check Live Fares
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
