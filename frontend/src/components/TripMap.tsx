"use client";

import "leaflet/dist/leaflet.css";
import { useEffect, useRef } from "react";
import type { DayPlan, TripStop } from "@/types/trip";

interface TripMapProps {
  stops: TripStop[];
  activeDay?: DayPlan;
}

export function TripMap({ stops, activeDay }: TripMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    let mapInstance: import("leaflet").Map | null = null;
    let cancelled = false;

    async function initMap() {
      if (!containerRef.current) return;
      const L = (await import("leaflet")).default;
      if (cancelled || !containerRef.current) return;

      const coords: Array<[number, number, string]> = [];
      if (activeDay) {
        for (const s of activeDay.stops) {
          if (s.lat != null && s.lon != null) {
            coords.push([s.lat, s.lon, `${s.time_slot}: ${s.title}`]);
          }
        }
      }
      if (!coords.length) {
        for (const stop of stops) {
          if (stop.geo) {
            coords.push([stop.geo.lat, stop.geo.lon, stop.city]);
          }
        }
      }

      const center: [number, number] = coords[0]
        ? [coords[0][0], coords[0][1]]
        : [20, 0];
      mapInstance = L.map(containerRef.current).setView(
        center,
        coords.length ? 12 : 2
      );
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors",
      }).addTo(mapInstance);

      const latLngs: Array<[number, number]> = [];
      for (const [lat, lon, label] of coords) {
        latLngs.push([lat, lon]);
        L.circleMarker([lat, lon], {
          radius: 7,
          color: "#0f626a",
          fillColor: "#0f626a",
          fillOpacity: 0.85,
        })
          .bindPopup(label)
          .addTo(mapInstance);
      }

      if (latLngs.length >= 2) {
        L.polyline(latLngs, { color: "#0f626a", weight: 2.5, dashArray: "5 5" }).addTo(
          mapInstance
        );
        mapInstance.fitBounds(latLngs, { padding: [30, 30] });
      }
    }

    initMap();
    return () => {
      cancelled = true;
      mapInstance?.remove();
    };
  }, [stops, activeDay]);

  return (
    <div className="overflow-hidden rounded-xl border border-stone-200 bg-white">
      <div className="border-b border-stone-100 px-4 py-2 text-xs font-medium text-stone-600">
        {activeDay ? `Day ${activeDay.day_number} Map · ${activeDay.stop_city}` : "Route Map"}
      </div>
      <div ref={containerRef} className="h-80 w-full" />
    </div>
  );
}
