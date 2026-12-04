"use client";

interface AgentProgressProps {
  completedNodes: string[];
  activeNode: string | null;
  isStreaming: boolean;
  serverReady: boolean;
}

const STAGES = [
  { id: "intake", label: "Requirements" },
  { id: "weather", label: "Weather" },
  { id: "transport", label: "Transport" },
  { id: "stays", label: "Stays" },
  { id: "attractions", label: "Spots" },
  { id: "logistics", label: "Logistics" },
  { id: "itinerary", label: "Itinerary" },
  { id: "validator", label: "Validation" },
];

export function AgentProgress({
  completedNodes,
  activeNode,
  isStreaming,
  serverReady,
}: AgentProgressProps) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-stone-200 bg-white px-5 py-3">
      <div className="flex flex-wrap items-center gap-2">
        {STAGES.map((stage) => {
          const done = completedNodes.includes(stage.id);
          const active = activeNode === stage.id && isStreaming;
          return (
            <span
              key={stage.id}
              className={`rounded-full px-2.5 py-1 text-xs font-medium transition ${
                done
                  ? "bg-teal-50 text-teal-800 ring-1 ring-teal-200"
                  : active
                    ? "bg-amber-50 text-amber-800 ring-1 ring-amber-300"
                    : "bg-stone-100 text-stone-500"
              }`}
            >
              {stage.label}
            </span>
          );
        })}
      </div>
      <div className="text-xs text-stone-500">
        {!serverReady
          ? "Waking up server..."
          : isStreaming
            ? "Agent running..."
            : "Ready"}
      </div>
    </div>
  );
}
