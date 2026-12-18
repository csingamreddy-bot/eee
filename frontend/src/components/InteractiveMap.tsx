"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Layers, LocateFixed, MapPin, Navigation2, Route } from "lucide-react";
import type { StopItem, TripPlanResponse } from "@/types/travel";

interface InteractiveMapProps {
  plan: TripPlanResponse | null;
  selectedDay: number | "all";
  onChangeSelectedDay: (day: number | "all") => void;
  focusedStopId: string | null;
  onSelectStop?: (stop: StopItem) => void;
}

const DAY_COLORS = [
  "#3b82f6", // Day 1 blue
  "#10b981", // Day 2 emerald
  "#f59e0b", // Day 3 amber
  "#ec4899", // Day 4 pink
  "#8b5cf6", // Day 5 violet
  "#06b6d4", // Day 6 cyan
  "#f97316", // Day 7 orange
];

function getDayColor(dayNumber: number): string {
  return DAY_COLORS[(dayNumber - 1) % DAY_COLORS.length];
}

declare global {
  interface Window {
    google?: {
      maps: {
        Map: new (el: HTMLElement, opts: Record<string, unknown>) => {
          fitBounds: (bounds: unknown, padding?: number) => void;
          panTo: (pos: { lat: number; lng: number }) => void;
          setZoom: (z: number) => void;
        };
        LatLngBounds: new () => {
          extend: (pos: { lat: number; lng: number }) => void;
        };
        Polyline: new (opts: Record<string, unknown>) => { setMap: (m: unknown) => void };
        Marker: new (opts: Record<string, unknown>) => {
          setMap: (m: unknown) => void;
          addListener: (ev: string, fn: () => void) => void;
        };
        InfoWindow: new (opts: { content: string }) => {
          open: (map: unknown, marker: unknown) => void;
        };
        SymbolPath: { CIRCLE: unknown };
      };
    };
  }
}

export function InteractiveMap({
  plan,
  selectedDay,
  onChangeSelectedDay,
  focusedStopId,
  onSelectStop,
}: InteractiveMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const leafletMapRef = useRef<import("leaflet").Map | null>(null);
  const layerGroupRef = useRef<import("leaflet").LayerGroup | null>(null);
  const markerMapRef = useRef<Map<string, import("leaflet").Marker>>(new Map());
  const tileLayerRef = useRef<import("leaflet").TileLayer | null>(null);

  const [tileStyle, setTileStyle] = useState<"dark" | "voyager">("dark");
  const [googleReady, setGoogleReady] = useState(false);

  const googleMapsKey = process.env.NEXT_PUBLIC_GOOGLE_MAPS_API_KEY?.trim() || "";
  const useGoogleJsApi = Boolean(googleMapsKey);

  const visibleStops = useMemo(() => {
    if (!plan) return [];
    if (selectedDay === "all") {
      return plan.days.flatMap((d) => d.stops);
    }
    const dayObj = plan.days.find((d) => d.day_number === selectedDay);
    return dayObj ? dayObj.stops : [];
  }, [plan, selectedDay]);

  const routeCoordinates = useMemo<[number, number][]>(() => {
    if (!plan) return [];
    if (selectedDay === "all" && plan.route.polyline_points.length >= 2) {
      return plan.route.polyline_points;
    }
    return visibleStops.map((s) => [s.location.lat, s.location.lng]);
  }, [plan, selectedDay, visibleStops]);

  // Load Google Maps JS API if key is configured
  useEffect(() => {
    if (!useGoogleJsApi) return;
    if (window.google?.maps) {
      setGoogleReady(true);
      return;
    }
    const existing = document.querySelector<HTMLScriptElement>(
      'script[data-google-maps-sdk="true"]'
    );
    if (existing) {
      existing.addEventListener("load", () => setGoogleReady(true));
      return;
    }
    const script = document.createElement("script");
    script.src = `https://maps.googleapis.com/maps/api/js?key=${encodeURIComponent(
      googleMapsKey
    )}`;
    script.async = true;
    script.defer = true;
    script.dataset.googleMapsSdk = "true";
    script.onload = () => setGoogleReady(true);
    document.head.appendChild(script);
  }, [googleMapsKey, useGoogleJsApi]);

  // Google Maps JS API render
  useEffect(() => {
    if (!useGoogleJsApi || !googleReady || !containerRef.current || !window.google?.maps) {
      return;
    }
    const gmaps = window.google.maps;
    const center = visibleStops[0]
      ? { lat: visibleStops[0].location.lat, lng: visibleStops[0].location.lng }
      : { lat: 36.6, lng: -121.89 };

    const map = new gmaps.Map(containerRef.current, {
      center,
      zoom: 7,
      mapTypeControl: false,
      streetViewControl: false,
    });

    if (routeCoordinates.length >= 2) {
      const polyline = new gmaps.Polyline({
        path: routeCoordinates.map(([lat, lng]) => ({ lat, lng })),
        geodesic: true,
        strokeColor: "#3b82f6",
        strokeOpacity: 0.9,
        strokeWeight: 4,
      });
      polyline.setMap(map);
    }

    const bounds = new gmaps.LatLngBounds();
    visibleStops.forEach((stop) => {
      const pos = { lat: stop.location.lat, lng: stop.location.lng };
      bounds.extend(pos);
      const marker = new gmaps.Marker({
        position: pos,
        map,
        title: stop.name,
        label: {
          text: `${stop.day_number}.${stop.order_index}`,
          color: "#ffffff",
          fontSize: "11px",
          fontWeight: "bold",
        },
      });
      const info = new gmaps.InfoWindow({
        content: `<div style="color:#0f172a;max-width:220px"><strong>${stop.name}</strong><br/><span style="font-size:12px">Day ${stop.day_number} · ${stop.time_slot}</span><p style="font-size:12px;margin:4px 0 0">${stop.description}</p></div>`,
      });
      marker.addListener("click", () => {
        info.open(map, marker);
        onSelectStop?.(stop);
      });
      if (focusedStopId === stop.id) {
        map.panTo(pos);
        map.setZoom(12);
        info.open(map, marker);
      }
    });

    if (visibleStops.length > 1 && !focusedStopId) {
      map.fitBounds(bounds, 48);
    }
  }, [useGoogleJsApi, googleReady, visibleStops, routeCoordinates, focusedStopId, onSelectStop]);

  // Leaflet Interactive Map (Demo / OpenStreetMap mode)
  useEffect(() => {
    if (useGoogleJsApi || !containerRef.current) return;

    let cancelled = false;
    (async () => {
      const L = await import("leaflet");
      if (cancelled || !containerRef.current) return;

      if (!leafletMapRef.current) {
        const map = L.map(containerRef.current, {
          center: [36.6, -121.89],
          zoom: 6,
          zoomControl: true,
        });
        leafletMapRef.current = map;
        layerGroupRef.current = L.layerGroup().addTo(map);
      }

      const map = leafletMapRef.current;
      const layerGroup = layerGroupRef.current!;

      // Update base tile layer
      if (tileLayerRef.current) {
        map.removeLayer(tileLayerRef.current);
      }
      const tileUrl =
        tileStyle === "dark"
          ? "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
          : "https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png";

      tileLayerRef.current = L.tileLayer(tileUrl, {
        attribution: "&copy; OpenStreetMap &copy; CARTO",
        maxZoom: 19,
      }).addTo(map);

      // Clear previous markers & polylines
      layerGroup.clearLayers();
      markerMapRef.current.clear();

      if (routeCoordinates.length >= 2) {
        L.polyline(routeCoordinates, {
          color: "#38bdf8",
          weight: 4,
          opacity: 0.85,
          lineJoin: "round",
        }).addTo(layerGroup);
      }

      const latLngs: [number, number][] = [];
      visibleStops.forEach((stop) => {
        const latLng: [number, number] = [stop.location.lat, stop.location.lng];
        latLngs.push(latLng);
        const color = getDayColor(stop.day_number);
        const isFocused = focusedStopId === stop.id;

        const icon = L.divIcon({
          className: "custom-stop-marker",
          html: `<div style="
            display:flex;align-items:center;justify-content:center;
            min-width:${isFocused ? 34 : 28}px;height:${isFocused ? 34 : 28}px;padding:0 6px;
            border-radius:9999px;background:${color};color:#fff;
            border:2px solid ${isFocused ? "#ffffff" : "rgba(15,23,42,0.9)"};
            box-shadow:0 4px 14px rgba(0,0,0,0.5);
            font-size:11px;font-weight:700;font-family:monospace;
          ">${stop.day_number}.${stop.order_index}</div>`,
          iconSize: [isFocused ? 34 : 28, isFocused ? 34 : 28],
          iconAnchor: [isFocused ? 17 : 14, isFocused ? 17 : 14],
        });

        const marker = L.marker(latLng, { icon }).addTo(layerGroup);
        marker.bindPopup(`
          <div style="min-width:190px;font-family:system-ui,sans-serif">
            <div style="font-size:11px;font-weight:700;color:${color};text-transform:uppercase">
              Day ${stop.day_number} · ${stop.time_slot} · ${stop.category}
            </div>
            <div style="font-size:14px;font-weight:700;margin-top:2px;color:#f8fafc">
              ${stop.name}
            </div>
            <div style="font-size:12px;color:#cbd5e1;margin-top:4px;line-height:1.4">
              ${stop.description}
            </div>
            <div style="font-size:11px;color:#94a3b8;margin-top:6px">
              Est. Cost: $${stop.estimated_cost_usd.toFixed(0)} · Duration: ${stop.duration_hours}h
            </div>
          </div>
        `);

        marker.on("click", () => {
          onSelectStop?.(stop);
        });
        markerMapRef.current.set(stop.id, marker);
      });

      if (focusedStopId && markerMapRef.current.has(focusedStopId)) {
        const target = visibleStops.find((s) => s.id === focusedStopId);
        const marker = markerMapRef.current.get(focusedStopId);
        if (target && marker) {
          map.flyTo([target.location.lat, target.location.lng], 12, { duration: 0.8 });
          marker.openPopup();
        }
      } else if (latLngs.length >= 2) {
        map.fitBounds(L.latLngBounds(latLngs), { padding: [44, 44], maxZoom: 12 });
      } else if (latLngs.length === 1) {
        map.setView(latLngs[0], 11);
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [useGoogleJsApi, tileStyle, visibleStops, routeCoordinates, focusedStopId, onSelectStop]);

  // Cleanup Leaflet map on unmount
  useEffect(() => {
    return () => {
      if (leafletMapRef.current) {
        leafletMapRef.current.remove();
        leafletMapRef.current = null;
      }
    };
  }, []);

  const handleFitRoute = async () => {
    if (useGoogleJsApi || !leafletMapRef.current || visibleStops.length === 0) return;
    const L = await import("leaflet");
    const pts = visibleStops.map((s) => [s.location.lat, s.location.lng] as [number, number]);
    if (pts.length === 1) {
      leafletMapRef.current.setView(pts[0], 11);
    } else {
      leafletMapRef.current.fitBounds(L.latLngBounds(pts), { padding: [44, 44], maxZoom: 12 });
    }
  };

  return (
    <div className="relative flex h-[430px] w-full flex-col overflow-hidden rounded-2xl border border-slate-800/90 bg-slate-900/80 shadow-2xl lg:h-[520px]">
      {/* Top Overlay Controls */}
      <div className="pointer-events-none absolute left-3 right-3 top-3 z-[400] flex flex-wrap items-center justify-between gap-2">
        <div className="pointer-events-auto flex items-center gap-2 rounded-xl border border-slate-700/80 bg-slate-950/85 px-3 py-1.5 text-xs backdrop-blur-md">
          <MapPin className="h-3.5 w-3.5 text-brand-400" />
          <span className="font-semibold text-slate-200">
            {useGoogleJsApi
              ? "Live Google Maps JS API"
              : "Demo Map · Leaflet + OpenStreetMap"}
          </span>
        </div>

        <div className="pointer-events-auto flex items-center gap-1.5">
          {!useGoogleJsApi && (
            <>
              <button
                type="button"
                onClick={() => setTileStyle((s) => (s === "dark" ? "voyager" : "dark"))}
                className="flex items-center gap-1.5 rounded-xl border border-slate-700/80 bg-slate-950/85 px-2.5 py-1.5 text-[11px] font-medium text-slate-200 backdrop-blur-md transition hover:border-brand-400"
                title="Toggle dark/light map tiles"
              >
                <Layers className="h-3.5 w-3.5 text-sky-400" />
                <span>{tileStyle === "dark" ? "Dark" : "Streets"}</span>
              </button>
              <button
                type="button"
                onClick={handleFitRoute}
                className="flex items-center gap-1.5 rounded-xl border border-slate-700/80 bg-slate-950/85 px-2.5 py-1.5 text-[11px] font-medium text-slate-200 backdrop-blur-md transition hover:border-brand-400"
                title="Reset map bounds to full route"
              >
                <LocateFixed className="h-3.5 w-3.5 text-emerald-400" />
                <span>Fit</span>
              </button>
            </>
          )}
        </div>
      </div>

      {/* Map Canvas */}
      <div ref={containerRef} className="h-full w-full flex-1" />

      {/* Bottom HUD: Day Filter + Telemetry */}
      {plan && (
        <div className="pointer-events-none absolute bottom-3 left-3 right-3 z-[400] flex flex-wrap items-end justify-between gap-2">
          {/* Day Filter Pills */}
          <div className="pointer-events-auto flex max-w-full items-center gap-1 overflow-x-auto rounded-xl border border-slate-700/80 bg-slate-950/85 p-1 backdrop-blur-md">
            <button
              type="button"
              onClick={() => onChangeSelectedDay("all")}
              className={`shrink-0 rounded-lg px-2.5 py-1 text-[11px] font-semibold transition ${
                selectedDay === "all"
                  ? "bg-brand-500 text-white"
                  : "text-slate-300 hover:bg-slate-800"
              }`}
            >
              All Days
            </button>
            {plan.days.map((d) => (
              <button
                key={d.day_number}
                type="button"
                onClick={() => onChangeSelectedDay(d.day_number)}
                className={`flex shrink-0 items-center gap-1.5 rounded-lg px-2.5 py-1 text-[11px] font-semibold transition ${
                  selectedDay === d.day_number
                    ? "bg-slate-800 text-white ring-1 ring-white/25"
                    : "text-slate-400 hover:bg-slate-800/70 hover:text-slate-200"
                }`}
              >
                <span
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: getDayColor(d.day_number) }}
                />
                <span>D{d.day_number}</span>
              </button>
            ))}
          </div>

          {/* Route Telemetry */}
          <div className="pointer-events-auto flex items-center gap-3 rounded-xl border border-slate-700/80 bg-slate-950/85 px-3 py-1.5 font-mono text-[11px] text-slate-200 backdrop-blur-md">
            <span className="flex items-center gap-1">
              <Route className="h-3.5 w-3.5 text-sky-400" />
              {plan.route.total_distance_km.toFixed(0)} km ({plan.route.total_distance_miles.toFixed(0)} mi)
            </span>
            <span className="text-slate-600">|</span>
            <span className="flex items-center gap-1">
              <Navigation2 className="h-3.5 w-3.5 text-emerald-400" />
              {plan.route.total_drive_hours.toFixed(1)}h drive
            </span>
          </div>
        </div>
      )}
    </div>
  );
}
