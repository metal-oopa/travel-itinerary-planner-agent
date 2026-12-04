"use client";

import { useState } from "react";
import type { TripPreferences } from "@/types/trip";

interface TripSetupFormProps {
  disabled: boolean;
  onSubmit: (prompt: string, prefs: Partial<TripPreferences>) => void;
}

export function TripSetupForm({ disabled, onSubmit }: TripSetupFormProps) {
  const [prompt, setPrompt] = useState("");
  const [origin, setOrigin] = useState("");
  const [destinations, setDestinations] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [travelers, setTravelers] = useState(2);
  const [budget, setBudget] = useState(2000);
  const [currency, setCurrency] = useState("USD");

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const destList = destinations
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    onSubmit(prompt, {
      origin: origin.trim(),
      destinations: destList,
      start_date: startDate,
      end_date: endDate,
      travelers_count: travelers,
      budget_amount: budget,
      budget_currency: currency,
    });
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      <div>
        <label className="mb-1 block text-xs font-medium text-stone-600">
          Describe your trip
        </label>
        <textarea
          rows={3}
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="e.g. 7 days in Tokyo and Kyoto, food markets, shrines, balanced pace..."
          className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm focus:border-teal-700 focus:outline-none"
        />
      </div>

      <div className="grid grid-cols-2 gap-2">
        <div>
          <label className="mb-1 block text-xs font-medium text-stone-600">
            Origin
          </label>
          <input
            type="text"
            value={origin}
            onChange={(e) => setOrigin(e.target.value)}
            placeholder="London"
            className="w-full rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-sm focus:border-teal-700 focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-stone-600">
            Stops (comma-sep)
          </label>
          <input
            type="text"
            value={destinations}
            onChange={(e) => setDestinations(e.target.value)}
            placeholder="Tokyo, Kyoto"
            className="w-full rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-sm focus:border-teal-700 focus:outline-none"
          />
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <div>
          <label className="mb-1 block text-xs font-medium text-stone-600">
            Start Date
          </label>
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="w-full rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-sm focus:border-teal-700 focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-stone-600">
            End Date
          </label>
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="w-full rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-sm focus:border-teal-700 focus:outline-none"
          />
        </div>
      </div>

      <div className="grid grid-cols-3 gap-2">
        <div>
          <label className="mb-1 block text-xs font-medium text-stone-600">
            Travelers
          </label>
          <input
            type="number"
            min={1}
            value={travelers}
            onChange={(e) => setTravelers(Number(e.target.value) || 1)}
            className="w-full rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-sm focus:border-teal-700 focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-stone-600">
            Budget
          </label>
          <input
            type="number"
            min={0}
            value={budget}
            onChange={(e) => setBudget(Number(e.target.value) || 0)}
            className="w-full rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-sm focus:border-teal-700 focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-stone-600">
            Currency
          </label>
          <input
            type="text"
            maxLength={3}
            value={currency}
            onChange={(e) => setCurrency(e.target.value.toUpperCase())}
            className="w-full rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-sm focus:border-teal-700 focus:outline-none"
          />
        </div>
      </div>

      <button
        type="submit"
        disabled={disabled}
        className="w-full rounded-lg bg-teal-800 py-2.5 text-sm font-medium text-white transition hover:bg-teal-900 disabled:opacity-50"
      >
        {disabled ? "Planning Trip..." : "Plan My Trip"}
      </button>
    </form>
  );
}
