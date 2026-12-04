"use client";

import { useState } from "react";
import type { BudgetBreakdown, TripLogisticsBrief } from "@/types/trip";

interface LogisticsKitProps {
  budget?: BudgetBreakdown;
  logistics?: TripLogisticsBrief;
  fxRates?: Record<string, number>;
}

export function LogisticsKit({
  budget,
  logistics,
  fxRates = {},
}: LogisticsKitProps) {
  const [checked, setChecked] = useState<Record<number, boolean>>({});
  const [fxAmount, setFxAmount] = useState("100");

  const currencies = Object.keys(fxRates);
  const [targetCur, setTargetCur] = useState(
    currencies.find((c) => c !== budget?.currency) || currencies[0] || ""
  );
  const rate = targetCur ? fxRates[targetCur] : undefined;
  const converted =
    rate && Number(fxAmount) ? (Number(fxAmount) * rate).toFixed(2) : null;

  return (
    <div className="space-y-4">
      {budget && (
        <div className="rounded-xl border border-stone-200 bg-white p-4">
          <div className="flex items-center justify-between">
            <h4 className="font-semibold text-slate-900">
              Budget Breakdown ({budget.currency})
            </h4>
            <span
              className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                budget.within_budget
                  ? "bg-teal-50 text-teal-800"
                  : "bg-amber-100 text-amber-900"
              }`}
            >
              {budget.within_budget ? "Within Budget" : "Over Budget"}
            </span>
          </div>

          <div className="mt-3 grid grid-cols-2 gap-2 text-xs text-stone-700">
            <div>Transport: {budget.transport_total.toLocaleString()} {budget.currency}</div>
            <div>Stays: {budget.stays_total.toLocaleString()} {budget.currency}</div>
            <div>Food: {budget.food_total.toLocaleString()} {budget.currency}</div>
            <div>Activities: {budget.activities_total.toLocaleString()} {budget.currency}</div>
            <div>Local Transit & Misc: {budget.local_transit_and_misc.toLocaleString()} {budget.currency}</div>
            <div className="font-semibold text-slate-900">
              Total: {budget.grand_total.toLocaleString()} {budget.currency}
            </div>
          </div>

          {budget.budget_notes && (
            <p className="mt-2 text-xs text-stone-500">{budget.budget_notes}</p>
          )}
        </div>
      )}

      {currencies.length > 0 && (
        <div className="rounded-xl border border-stone-200 bg-white p-4">
          <h4 className="font-semibold text-slate-900">Quick FX Converter</h4>
          <div className="mt-2 flex flex-wrap items-center gap-2 text-xs">
            <input
              type="number"
              value={fxAmount}
              onChange={(e) => setFxAmount(e.target.value)}
              className="w-24 rounded border border-stone-300 px-2 py-1"
            />
            <span className="font-medium text-stone-700">
              {budget?.currency || "USD"} →
            </span>
            <select
              value={targetCur}
              onChange={(e) => setTargetCur(e.target.value)}
              className="rounded border border-stone-300 px-2 py-1"
            >
              {currencies.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
            {converted && (
              <span className="font-semibold text-teal-900">
                = {converted} {targetCur}
              </span>
            )}
          </div>
        </div>
      )}

      {logistics && (
        <div className="rounded-xl border border-stone-200 bg-white p-4 space-y-3">
          <h4 className="font-semibold text-slate-900">Trip Practicalities & Packing</h4>
          <div className="space-y-1.5 text-xs text-stone-700">
            {logistics.visa_entry_summary && (
              <p><strong>Visa & Entry:</strong> {logistics.visa_entry_summary}</p>
            )}
            {logistics.sim_connectivity && (
              <p><strong>SIM / eSIM:</strong> {logistics.sim_connectivity}</p>
            )}
            {logistics.power_plugs && (
              <p><strong>Power & Plugs:</strong> {logistics.power_plugs}</p>
            )}
            {logistics.tipping_and_etiquette && (
              <p><strong>Tipping & Etiquette:</strong> {logistics.tipping_and_etiquette}</p>
            )}
            {logistics.safety_and_emergency && (
              <p><strong>Safety:</strong> {logistics.safety_and_emergency}</p>
            )}
          </div>

          <ul className="space-y-1.5 border-t border-stone-100 pt-3">
            {logistics.packing_checklist.map((item, idx) => (
              <li key={idx} className="flex items-center gap-2 text-xs text-stone-700">
                <input
                  type="checkbox"
                  checked={!!checked[idx]}
                  onChange={() =>
                    setChecked((prev) => ({ ...prev, [idx]: !prev[idx] }))
                  }
                  className="h-3.5 w-3.5 accent-teal-800"
                />
                <span className="rounded bg-stone-100 px-1.5 py-0.5 text-[10px] font-medium text-stone-600">
                  {item.category}
                </span>
                <span className={checked[idx] ? "line-through text-stone-400" : ""}>
                  {item.item}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
