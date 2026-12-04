"use client";

import dynamic from "next/dynamic";
import { useState } from "react";
import { AgentProgress } from "@/components/AgentProgress";
import { AuthModal } from "@/components/AuthModal";
import { InterruptCard } from "@/components/InterruptCard";
import { ItineraryView } from "@/components/ItineraryView";
import { LogisticsKit } from "@/components/LogisticsKit";
import { RefinementBar } from "@/components/RefinementBar";
import { StaysPanel } from "@/components/StaysPanel";
import { TransportPanel } from "@/components/TransportPanel";
import { TripSetupForm } from "@/components/TripSetupForm";
import { WeatherPanel } from "@/components/WeatherPanel";
import { useTripAgent } from "@/hooks/useTripAgent";

const TripMap = dynamic(
  () => import("@/components/TripMap").then((m) => m.TripMap),
  { ssr: false }
);

type WorkspaceTab = "itinerary" | "transport" | "stays" | "weather";

export default function HomePage() {
  const {
    apiBase,
    token,
    user,
    serverReady,
    trips,
    threadId,
    tripState,
    activeNode,
    completedNodes,
    interrupt,
    isStreaming,
    error,
    saveToken,
    startTrip,
    resumeTrip,
    sendRefinement,
    loadTrip,
  } = useTripAgent();

  const [showAuth, setShowAuth] = useState(false);
  const [tab, setTab] = useState<WorkspaceTab>("itinerary");
  const [selectedDay, setSelectedDay] = useState(1);

  const itinerary = tripState.itinerary || [];
  const stops = tripState.stops || [];
  const activeDay =
    itinerary.find((d) => d.day_number === selectedDay) || itinerary[0];

  return (
    <div className="flex min-h-screen flex-col lg:flex-row">
      {/* Left Rail */}
      <aside className="w-full shrink-0 border-b border-stone-200 bg-stone-50 p-5 lg:w-88 lg:border-r lg:border-b-0">
        <div className="mb-5 flex items-center justify-between">
          <div>
            <h1 className="text-lg font-bold tracking-tight text-teal-900">
              VoyageGraph
            </h1>
            <p className="text-xs text-stone-500">
              Agentic AI Travel Studio
            </p>
          </div>
          {user ? (
            <button
              type="button"
              onClick={() => saveToken(null)}
              className="rounded-lg border border-stone-300 bg-white px-2.5 py-1 text-xs font-medium text-stone-700 hover:bg-stone-100"
            >
              {user.username} · Sign Out
            </button>
          ) : (
            <button
              type="button"
              onClick={() => setShowAuth(true)}
              className="rounded-lg bg-teal-800 px-3 py-1.5 text-xs font-medium text-white hover:bg-teal-900"
            >
              Sign In
            </button>
          )}
        </div>

        <TripSetupForm
          disabled={isStreaming || !token}
          onSubmit={(prompt, prefs) => startTrip(prompt, prefs)}
        />

        {!token && (
          <p className="mt-2 text-xs text-amber-800">
            Sign in to save trips and run the planning agent.
          </p>
        )}

        {trips.length > 0 && (
          <div className="mt-6">
            <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-stone-500">
              Saved Trips
            </h2>
            <div className="space-y-1.5">
              {trips.map((t) => (
                <button
                  key={t.thread_id}
                  type="button"
                  onClick={() => loadTrip(t.thread_id)}
                  className={`w-full rounded-lg border px-3 py-2 text-left text-xs transition ${
                    threadId === t.thread_id
                      ? "border-teal-700 bg-teal-50/70 text-teal-950"
                      : "border-stone-200 bg-white text-stone-700 hover:bg-stone-100"
                  }`}
                >
                  <div className="truncate font-medium">{t.title}</div>
                  {t.dates_summary && (
                    <div className="text-[11px] text-stone-500">
                      {t.dates_summary}
                    </div>
                  )}
                </button>
              ))}
            </div>
          </div>
        )}
      </aside>

      {/* Main Workspace */}
      <main className="flex flex-1 flex-col">
        <AgentProgress
          completedNodes={completedNodes}
          activeNode={activeNode}
          isStreaming={isStreaming}
          serverReady={serverReady}
        />

        <div className="flex-1 space-y-5 p-5">
          {error && (
            <div className="rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
              {error}
            </div>
          )}

          {tripState.validation_warnings &&
            tripState.validation_warnings.length > 0 && (
              <div className="rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-xs text-amber-900">
                <strong>Validation Notices:</strong>{" "}
                {tripState.validation_warnings.join(" · ")}
              </div>
            )}

          {interrupt && (
            <InterruptCard interrupt={interrupt} onResume={resumeTrip} />
          )}

          {/* Workspace Tabs */}
          <div className="flex flex-wrap gap-2 border-b border-stone-200 pb-2">
            {(
              [
                ["itinerary", "Itinerary & Map"],
                ["transport", "Flights, Trains & Buses"],
                ["stays", "Stays & Availability"],
                ["weather", "Weather, Budget & Kit"],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setTab(key)}
                className={`rounded-lg px-3.5 py-2 text-xs font-medium transition ${
                  tab === key
                    ? "bg-teal-800 text-white"
                    : "text-stone-600 hover:bg-stone-100"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          {tab === "itinerary" && (
            <div className="grid gap-5 xl:grid-cols-5">
              <div className="xl:col-span-3">
                <ItineraryView
                  itinerary={itinerary}
                  selectedDay={selectedDay}
                  onSelectDay={setSelectedDay}
                />
              </div>
              <div className="xl:col-span-2">
                <TripMap stops={stops} activeDay={activeDay} />
              </div>
            </div>
          )}

          {tab === "transport" && (
            <TransportPanel legs={tripState.transport_legs || []} />
          )}

          {tab === "stays" && (
            <StaysPanel
              stops={stops}
              staysByStop={tripState.stays_by_stop || {}}
            />
          )}

          {tab === "weather" && (
            <div className="grid gap-5 lg:grid-cols-2">
              <WeatherPanel stops={stops} />
              <LogisticsKit
                budget={tripState.budget}
                logistics={tripState.trip_logistics}
                fxRates={tripState.fx_rates}
              />
            </div>
          )}
        </div>

        <RefinementBar
          disabled={isStreaming || !threadId || !itinerary.length}
          onSend={sendRefinement}
        />
      </main>

      {(showAuth || !token) && (
        <AuthModal
          apiBase={apiBase}
          onSuccess={(t) => {
            saveToken(t);
            setShowAuth(false);
          }}
          onClose={token ? () => setShowAuth(false) : undefined}
        />
      )}
    </div>
  );
}
