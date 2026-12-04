"use client";

import { useState } from "react";
import type { InterruptPayload, TripStop } from "@/types/trip";

interface InterruptCardProps {
  interrupt: InterruptPayload;
  onResume: (payload: Record<string, unknown>) => void;
}

function addDays(isoDate: string, days: number): string {
  const d = new Date(`${isoDate}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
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
  const [stops, setStops] = useState<TripStop[]>(interrupt.proposed_stops || []);

  function updateStopNights(index: number, nextNights: number) {
    const safeNights = Math.max(1, nextNights);
    setStops((prev) => {
      const updated = prev.map((s, idx) =>
        idx === index ? { ...s, nights: safeNights } : { ...s }
      );
      let cursor = updated[0]?.arrival_date || startDate;
      return updated.map((s) => {
        const dep = cursor ? addDays(cursor, s.nights) : s.departure_date;
        const next = { ...s, arrival_date: cursor, departure_date: dep };
        cursor = dep;
        return next;
      });
    });
  }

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

      {stops.length >= 2 && (
        <div className="mt-4 space-y-2 rounded-lg border border-stone-200 bg-stone-50 p-3">
          <p className="text-xs font-semibold uppercase tracking-wide text-stone-600">
            Multi-Stop Night Split
          </p>
          <div className="grid gap-2 sm:grid-cols-2">
            {stops.map((stop, idx) => (
              <div
                key={stop.stop_index}
                className="flex items-center justify-between rounded bg-white px-3 py-2 text-xs"
              >
                <div>
                  <div className="font-medium text-slate-900">{stop.city}</div>
                  <div className="text-[11px] text-stone-500">
                    {stop.arrival_date} → {stop.departure_date}
                  </div>
                </div>
                <input
                  type="number"
                  min={1}
                  value={stop.nights}
                  onChange={(e) =>
                    updateStopNights(idx, Number(e.target.value) || 1)
                  }
                  className="w-16 rounded border border-stone-300 px-2 py-1 text-right text-xs"
                />
              </div>
            ))}
          </div>
        </div>
      )}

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
            end_date: stops.length >= 2 ? stops[stops.length - 1].departure_date : endDate,
            budget_amount: Number(budget) || 0,
            ...(stops.length >= 2 ? { proposed_stops: stops } : {}),
          })
        }
        className="mt-4 rounded-lg bg-teal-800 px-4 py-2 text-sm font-medium text-white hover:bg-teal-900"
      >
        Continue Planning
      </button>
    </div>
  );
}
