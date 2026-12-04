"use client";

import { useState } from "react";
import type { InterruptPayload } from "@/types/trip";

interface InterruptCardProps {
  interrupt: InterruptPayload;
  onResume: (payload: Record<string, unknown>) => void;
}

export function InterruptCard({ interrupt, onResume }: InterruptCardProps) {
  const [origin, setOrigin] = useState(interrupt.extracted_so_far?.origin || "");
  const [destinations, setDestinations] = useState(
    (interrupt.extracted_so_far?.destinations || []).join(", ")
  );
  const [startDate, setStartDate] = useState(
    interrupt.extracted_so_far?.start_date || ""
  );
  const [endDate, setEndDate] = useState(
    interrupt.extracted_so_far?.end_date || ""
  );
  const [budget, setBudget] = useState(
    String(interrupt.extracted_so_far?.budget_amount || "")
  );

  if (interrupt.type === "weather_advisory") {
    return (
      <div className="rounded-xl border border-amber-300 bg-amber-50/80 p-5 shadow-xs">
        <h3 className="text-base font-semibold text-amber-900">
          Weather Advisory
        </h3>
        <p className="mt-1 text-sm text-amber-800">
          {interrupt.message || interrupt.summary}
        </p>

        {interrupt.suggested_dates && interrupt.suggested_dates.length > 0 && (
          <div className="mt-4 space-y-2">
            <p className="text-xs font-medium uppercase tracking-wide text-amber-900">
              Suggested Alternative Windows
            </p>
            <div className="flex flex-wrap gap-2">
              {interrupt.suggested_dates.map((w) => (
                <button
                  key={`${w.start_date}-${w.end_date}`}
                  type="button"
                  onClick={() =>
                    onResume({
                      action: "switch_dates",
                      start_date: w.start_date,
                      end_date: w.end_date,
                    })
                  }
                  className="rounded-lg border border-teal-700 bg-white px-3 py-2 text-left text-xs font-medium text-teal-900 transition hover:bg-teal-50"
                >
                  <div>
                    {w.start_date} → {w.end_date}
                  </div>
                  <div className="text-[11px] text-stone-500">
                    {w.weather_summary}
                  </div>
                </button>
              ))}
            </div>
          </div>
        )}

        <div className="mt-4">
          <button
            type="button"
            onClick={() => onResume({ action: "proceed_anyway" })}
            className="rounded-lg bg-amber-700 px-4 py-2 text-xs font-medium text-white hover:bg-amber-800"
          >
            Keep My Dates & Plan Anyway
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-teal-200 bg-white p-5 shadow-xs">
      <h3 className="text-base font-semibold text-slate-900">
        A few quick details needed
      </h3>
      <p className="mt-1 text-sm text-stone-600">
        {interrupt.questions?.join(" ") ||
          "Please fill in the missing trip details to continue."}
      </p>

      <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
        <input
          type="text"
          value={origin}
          onChange={(e) => setOrigin(e.target.value)}
          placeholder="Origin city (e.g. London)"
          className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
        />
        <input
          type="text"
          value={destinations}
          onChange={(e) => setDestinations(e.target.value)}
          placeholder="Destinations (e.g. Rome, Florence)"
          className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
        />
        <input
          type="date"
          value={startDate}
          onChange={(e) => setStartDate(e.target.value)}
          className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
        />
        <input
          type="date"
          value={endDate}
          onChange={(e) => setEndDate(e.target.value)}
          className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
        />
        <input
          type="number"
          value={budget}
          onChange={(e) => setBudget(e.target.value)}
          placeholder="Total budget (e.g. 2000)"
          className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
        />
      </div>

      <button
        type="button"
        onClick={() =>
          onResume({
            origin,
            destinations: destinations
              .split(",")
              .map((s) => s.trim())
              .filter(Boolean),
            start_date: startDate,
            end_date: endDate,
            budget_amount: Number(budget) || 0,
          })
        }
        className="mt-4 rounded-lg bg-teal-800 px-4 py-2 text-sm font-medium text-white hover:bg-teal-900"
      >
        Continue Planning
      </button>
    </div>
  );
}
