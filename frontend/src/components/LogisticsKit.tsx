"use client";

import type { BudgetBreakdown, TripLogisticsBrief } from "@/types/trip";

interface LogisticsKitProps {
  budget?: BudgetBreakdown;
  logistics?: TripLogisticsBrief;
}

export function LogisticsKit({ budget, logistics }: LogisticsKitProps) {
  return (
    <div className="space-y-4">
      {budget && (
        <div className="rounded-xl border border-stone-200 bg-white p-4">
          <h4 className="font-semibold text-slate-900">
            Budget Summary ({budget.currency})
          </h4>
          <p className="mt-1 text-sm text-stone-600">
            Estimated Total: {budget.grand_total.toLocaleString()}{" "}
            {budget.currency}
          </p>
          {budget.budget_notes && (
            <p className="mt-1 text-xs text-stone-500">{budget.budget_notes}</p>
          )}
        </div>
      )}

      {logistics && (
        <div className="rounded-xl border border-stone-200 bg-white p-4">
          <h4 className="font-semibold text-slate-900">Packing & FX Kit</h4>
          {logistics.fx_notes.length > 0 && (
            <p className="mt-1 text-xs text-stone-600">
              FX: {logistics.fx_notes.join(" · ")}
            </p>
          )}
          <ul className="mt-3 space-y-1.5">
            {logistics.packing_checklist.map((item, idx) => (
              <li
                key={idx}
                className="flex items-center gap-2 text-sm text-stone-700"
              >
                <span className="rounded bg-stone-100 px-1.5 py-0.5 text-[10px] font-medium text-stone-600">
                  {item.category}
                </span>
                <span>{item.item}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
