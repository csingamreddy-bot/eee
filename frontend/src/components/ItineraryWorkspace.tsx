"use client";

import { useState } from "react";
import {
  Activity,
  Bookmark,
  CheckCircle2,
  Clock,
  Compass,
  Cpu,
  DollarSign,
  Download,
  Fuel,
  Hotel,
  MapPin,
  Plus,
  Route,
  Star,
  Trash2,
  Utensils,
  AlertTriangle,
} from "lucide-react";
import type {
  DayPlan,
  PlaceRecommendation,
  StopItem,
  TripPlanResponse,
} from "@/types/travel";

interface ItineraryWorkspaceProps {
  plan: TripPlanResponse;
  selectedDay: number | "all";
  focusedStopId: string | null;
  modifying: boolean;
  isSavedTrip: boolean;
  onSelectDay: (day: number | "all") => void;
  onFocusStop: (stop: StopItem) => void;
  onQuickModify: (instruction: string) => Promise<void>;
  onSaveTrip: () => void;
  onExportJson: () => void;
}

type WorkspaceTab = "itinerary" | "destinations" | "costs" | "agents";

const CATEGORY_BADGE: Record<string, string> = {
  scenic: "bg-sky-500/15 text-sky-300 border-sky-500/30",
  food: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  culture: "bg-violet-500/15 text-violet-300 border-violet-500/30",
  adventure: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  lodging: "bg-indigo-500/15 text-indigo-300 border-indigo-500/30",
  landmark: "bg-blue-500/15 text-blue-300 border-blue-500/30",
  transit: "bg-slate-500/15 text-slate-300 border-slate-500/30",
  shopping: "bg-pink-500/15 text-pink-300 border-pink-500/30",
};

export function ItineraryWorkspace({
  plan,
  selectedDay,
  focusedStopId,
  modifying,
  isSavedTrip,
  onSelectDay,
  onFocusStop,
  onQuickModify,
  onSaveTrip,
  onExportJson,
}: ItineraryWorkspaceProps) {
  const [activeTab, setActiveTab] = useState<WorkspaceTab>("itinerary");
  const [addingToDay, setAddingToDay] = useState<number | null>(null);
  const [newStopQuery, setNewStopQuery] = useState("");

  const displayedDays: DayPlan[] =
    selectedDay === "all"
      ? plan.days
      : plan.days.filter((d) => d.day_number === selectedDay);

  const handleAddStopSubmit = async (e: React.FormEvent, dayNumber: number) => {
    e.preventDefault();
    if (!newStopQuery.trim() || modifying) return;
    await onQuickModify(`Add ${newStopQuery.trim()} on day ${dayNumber}`);
    setNewStopQuery("");
    setAddingToDay(null);
  };

  const handleAddRecommendedPlace = async (place: PlaceRecommendation) => {
    if (modifying) return;
    const targetDay = selectedDay === "all" ? 1 : selectedDay;
    await onQuickModify(`Add ${place.name} on day ${targetDay}`);
    setActiveTab("itinerary");
  };

  const budgetPct = Math.min(
    100,
    Math.round((plan.costs.total_estimated_usd / Math.max(1, plan.costs.budget_target_usd)) * 100)
  );

  return (
    <div className="flex flex-col rounded-2xl border border-slate-800/90 bg-slate-900/75 shadow-2xl backdrop-blur-xl">
      {/* Header Summary */}
      <div className="border-b border-slate-800 p-4 sm:p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="mb-1 flex flex-wrap items-center gap-2">
              <span
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${
                  plan.data_source === "real_api"
                    ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
                    : "border-amber-500/40 bg-amber-500/10 text-amber-300"
                }`}
              >
                <span className="h-1.5 w-1.5 rounded-full bg-current" />
                {plan.source_label}
              </span>
              <span className="rounded-full border border-slate-700 bg-slate-950/70 px-2.5 py-0.5 text-[11px] text-slate-300">
                {plan.intent.duration_days} Days · {plan.intent.travelers} Traveler(s) ·{" "}
                <span className="capitalize">{plan.intent.pace}</span> Pace
              </span>
            </div>
            <h2 className="text-lg font-bold text-white sm:text-xl">{plan.title}</h2>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onExportJson}
              className="flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-950/80 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-slate-500 hover:text-white"
              title="Download itinerary JSON"
            >
              <Download className="h-3.5 w-3.5 text-slate-400" />
              <span className="hidden sm:inline">Export</span>
            </button>
            <button
              type="button"
              onClick={onSaveTrip}
              className="flex items-center gap-1.5 rounded-xl bg-emerald-500 px-3.5 py-1.5 text-xs font-semibold text-slate-950 shadow-md shadow-emerald-500/20 transition hover:bg-emerald-400"
            >
              <Bookmark className="h-3.5 w-3.5" />
              <span>{isSavedTrip ? "Save Snapshot" : "Save Trip"}</span>
            </button>
          </div>
        </div>

        {/* Warnings if partial fallback occurred */}
        {plan.warnings.length > 0 && (
          <div className="mt-3 rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
            <div className="flex items-center gap-1.5 font-semibold">
              <AlertTriangle className="h-3.5 w-3.5" />
              <span>Fallback Notices</span>
            </div>
            <ul className="mt-1 list-disc pl-5 text-[11px] text-amber-200/90">
              {plan.warnings.map((w, i) => (
                <li key={i}>{w}</li>
              ))}
            </ul>
          </div>
        )}

        {/* Quick KPI Strip */}
        <div className="mt-4 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-2.5">
            <div className="text-[11px] text-slate-400">Total Distance</div>
            <div className="mt-0.5 font-mono text-sm font-bold text-white">
              {plan.route.total_distance_km.toFixed(0)} km
              <span className="ml-1 text-[11px] font-normal text-slate-400">
                ({plan.route.total_distance_miles.toFixed(0)} mi)
              </span>
            </div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-2.5">
            <div className="text-[11px] text-slate-400">Drive Time</div>
            <div className="mt-0.5 font-mono text-sm font-bold text-white">
              {plan.route.total_drive_hours.toFixed(1)} hrs
            </div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-2.5">
            <div className="text-[11px] text-slate-400">Est. Total Cost</div>
            <div
              className={`mt-0.5 font-mono text-sm font-bold ${
                plan.costs.within_budget ? "text-emerald-400" : "text-amber-400"
              }`}
            >
              ${plan.costs.total_estimated_usd.toLocaleString()}
              <span className="ml-1 text-[11px] font-normal text-slate-400">
                / ${plan.costs.budget_target_usd.toLocaleString()}
              </span>
            </div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-2.5">
            <div className="text-[11px] text-slate-400">Per Traveler</div>
            <div className="mt-0.5 font-mono text-sm font-bold text-sky-300">
              ${plan.costs.per_person_usd.toLocaleString()}
            </div>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="mt-4 flex gap-1 overflow-x-auto rounded-xl bg-slate-950/90 p-1">
          {(
            [
              { id: "itinerary", label: `Day-Wise Plan (${plan.days.length})`, icon: Compass },
              {
                id: "destinations",
                label: `Destinations (${plan.recommended_destinations.length})`,
                icon: MapPin,
              },
              { id: "costs", label: "Route & Costs", icon: DollarSign },
              { id: "agents", label: `Agent Pipeline (${plan.agent_trace.length})`, icon: Cpu },
            ] as const
          ).map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                className={`flex shrink-0 items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  active
                    ? "bg-brand-500 text-white shadow"
                    : "text-slate-400 hover:bg-slate-900 hover:text-slate-200"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Tab Body */}
      <div className="max-h-[680px] overflow-y-auto p-4 sm:p-5">
        {activeTab === "itinerary" && (
          <div className="space-y-5">
            {/* Day Filter Strip */}
            <div className="flex flex-wrap items-center gap-1.5">
              <button
                type="button"
                onClick={() => onSelectDay("all")}
                className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition ${
                  selectedDay === "all"
                    ? "border-brand-400 bg-brand-500/20 text-brand-300"
                    : "border-slate-800 bg-slate-950/60 text-slate-400 hover:text-white"
                }`}
              >
                All Days
              </button>
              {plan.days.map((d) => (
                <button
                  key={d.day_number}
                  type="button"
                  onClick={() => onSelectDay(d.day_number)}
                  className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition ${
                    selectedDay === d.day_number
                      ? "border-brand-400 bg-brand-500/20 text-brand-300"
                      : "border-slate-800 bg-slate-950/60 text-slate-400 hover:text-white"
                  }`}
                >
                  Day {d.day_number}
                </button>
              ))}
            </div>

            {displayedDays.map((day) => (
              <div
                key={day.day_number}
                className="rounded-2xl border border-slate-800/90 bg-slate-950/65 p-4"
              >
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 pb-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="rounded-md bg-brand-500/20 px-2 py-0.5 font-mono text-xs font-bold text-brand-300">
                        DAY {day.day_number}
                      </span>
                      <h3 className="text-sm font-bold text-white sm:text-base">
                        {day.title}
                      </h3>
                    </div>
                    <p className="mt-1 text-xs text-slate-400">{day.summary}</p>
                  </div>

                  <div className="flex items-center gap-2 font-mono text-[11px] text-slate-300">
                    <span>{day.total_distance_km.toFixed(0)} km</span>
                    <span className="text-slate-600">·</span>
                    <span>{day.total_drive_minutes}m drive</span>
                    <span className="text-slate-600">·</span>
                    <span className="text-emerald-400">
                      ${day.estimated_day_cost_usd.toFixed(0)}
                    </span>
                  </div>
                </div>

                {/* Stops Timeline */}
                <div className="space-y-3">
                  {day.stops.map((stop) => {
                    const focused = focusedStopId === stop.id;
                    const badgeCls =
                      CATEGORY_BADGE[stop.category] || CATEGORY_BADGE.landmark;

                    return (
                      <div
                        key={stop.id}
                        onClick={() => onFocusStop(stop)}
                        className={`group cursor-pointer rounded-xl border p-3 transition ${
                          focused
                            ? "border-brand-400 bg-brand-500/10"
                            : "border-slate-800/90 bg-slate-900/70 hover:border-slate-700"
                        }`}
                      >
                        <div className="flex flex-wrap items-start justify-between gap-2">
                          <div className="flex items-start gap-3">
                            <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-slate-800 font-mono text-xs font-bold text-sky-300">
                              {stop.day_number}.{stop.order_index}
                            </div>
                            <div>
                              <div className="flex flex-wrap items-center gap-2">
                                <span className="text-sm font-semibold text-white">
                                  {stop.name}
                                </span>
                                <span
                                  className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase ${badgeCls}`}
                                >
                                  {stop.category}
                                </span>
                              </div>
                              <div className="mt-1 flex flex-wrap items-center gap-3 text-[11px] text-slate-400">
                                <span className="flex items-center gap-1">
                                  <Clock className="h-3 w-3 text-slate-500" />
                                  {stop.time_slot} ({stop.duration_hours}h)
                                </span>
                                {stop.distance_from_prev_km > 0 && (
                                  <span className="flex items-center gap-1 font-mono text-sky-300/90">
                                    <Route className="h-3 w-3" />+{stop.distance_from_prev_km.toFixed(1)} km (
                                    {stop.drive_time_from_prev_min}m)
                                  </span>
                                )}
                                <span className="font-mono text-emerald-300">
                                  ${stop.estimated_cost_usd.toFixed(0)}
                                </span>
                              </div>
                              <p className="mt-1.5 text-xs leading-relaxed text-slate-300">
                                {stop.description}
                              </p>
                              {stop.address && (
                                <p className="mt-1 text-[11px] text-slate-500">
                                  {stop.address} · ({stop.location.lat.toFixed(3)},{" "}
                                  {stop.location.lng.toFixed(3)})
                                </p>
                              )}
                            </div>
                          </div>

                          <div className="flex items-center gap-1">
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation();
                                onFocusStop(stop);
                              }}
                              className="rounded-lg border border-slate-700/80 px-2 py-1 text-[11px] font-medium text-slate-300 transition hover:border-brand-400 hover:text-white"
                              title="Focus this stop on the map"
                            >
                              Focus
                            </button>
                            {day.stops.length > 1 && (
                              <button
                                type="button"
                                disabled={modifying}
                                onClick={(e) => {
                                  e.stopPropagation();
                                  onQuickModify(`Remove ${stop.name}`);
                                }}
                                className="rounded-lg p-1.5 text-slate-500 transition hover:bg-rose-500/15 hover:text-rose-300 disabled:opacity-40"
                                title="Remove stop"
                              >
                                <Trash2 className="h-3.5 w-3.5" />
                              </button>
                            )}
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>

                {/* Inline Add Stop to Day */}
                <div className="mt-3 flex items-center justify-between pt-1">
                  <span className="flex items-center gap-1.5 text-[11px] text-slate-400">
                    <Hotel className="h-3.5 w-3.5 text-indigo-400" />
                    Overnight zone:{" "}
                    <strong className="text-slate-200">{day.overnight_city}</strong>
                  </span>

                  {addingToDay === day.day_number ? (
                    <form
                      onSubmit={(e) => handleAddStopSubmit(e, day.day_number)}
                      className="flex items-center gap-1.5"
                    >
                      <input
                        type="text"
                        value={newStopQuery}
                        onChange={(e) => setNewStopQuery(e.target.value)}
                        placeholder="e.g., Sunset coffee overlook"
                        className="rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 text-xs text-white placeholder-slate-500 focus:border-brand-500 focus:outline-none"
                      />
                      <button
                        type="submit"
                        disabled={modifying || !newStopQuery.trim()}
                        className="rounded-lg bg-brand-500 px-2.5 py-1 text-xs font-semibold text-white hover:bg-brand-400 disabled:opacity-50"
                      >
                        Add
                      </button>
                      <button
                        type="button"
                        onClick={() => setAddingToDay(null)}
                        className="rounded-lg px-2 py-1 text-xs text-slate-400 hover:text-white"
                      >
                        Cancel
                      </button>
                    </form>
                  ) : (
                    <button
                      type="button"
                      onClick={() => setAddingToDay(day.day_number)}
                      className="flex items-center gap-1 rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1 text-[11px] font-medium text-slate-300 transition hover:border-brand-400/50 hover:text-white"
                    >
                      <Plus className="h-3 w-3 text-brand-400" />
                      <span>Add Stop to Day {day.day_number}</span>
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}

        {activeTab === "destinations" && (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {plan.recommended_destinations.map((place) => (
              <div
                key={place.id}
                className="flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-950/70 p-4"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="text-[10px] font-semibold uppercase tracking-wider text-brand-400">
                        {place.category} · {place.data_source === "real_api" ? "Google Places" : "Demo Catalog"}
                      </span>
                      <h4 className="mt-0.5 text-sm font-bold text-white">{place.name}</h4>
                    </div>
                    <span className="flex items-center gap-1 rounded-lg bg-amber-500/15 px-2 py-0.5 font-mono text-xs font-semibold text-amber-300">
                      <Star className="h-3 w-3 fill-amber-400 text-amber-400" />
                      {place.rating.toFixed(1)}
                    </span>
                  </div>
                  <p className="mt-2 text-xs leading-relaxed text-slate-300">
                    {place.description}
                  </p>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-slate-800/80 pt-3">
                  <span className="font-mono text-xs text-slate-400">
                    ~${place.estimated_cost_usd.toFixed(0)} · {place.recommended_duration_hours}h
                  </span>
                  <button
                    type="button"
                    disabled={modifying}
                    onClick={() => handleAddRecommendedPlace(place)}
                    className="flex items-center gap-1 rounded-lg bg-brand-500/20 px-2.5 py-1 text-xs font-semibold text-brand-300 transition hover:bg-brand-500 hover:text-white disabled:opacity-40"
                  >
                    <Plus className="h-3.5 w-3.5" />
                    <span>Add to Itinerary</span>
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {activeTab === "costs" && (
          <div className="space-y-5">
            {/* Budget Utilization Bar */}
            <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
              <div className="mb-2 flex items-center justify-between text-xs">
                <span className="font-semibold text-slate-200">
                  Budget Utilization (${plan.costs.total_estimated_usd.toLocaleString()} of $
                  {plan.costs.budget_target_usd.toLocaleString()})
                </span>
                <span
                  className={`font-semibold ${
                    plan.costs.within_budget ? "text-emerald-400" : "text-amber-400"
                  }`}
                >
                  {plan.costs.within_budget
                    ? `$${Math.abs(plan.costs.budget_delta_usd).toLocaleString()} under budget`
                    : `$${Math.abs(plan.costs.budget_delta_usd).toLocaleString()} over budget`}
                </span>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-800">
                <div
                  className={`h-full rounded-full transition-all ${
                    plan.costs.within_budget ? "bg-emerald-500" : "bg-amber-500"
                  }`}
                  style={{ width: `${budgetPct}%` }}
                />
              </div>

              <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-5">
                {[
                  { label: "Fuel", value: plan.costs.fuel_usd, icon: Fuel, color: "text-sky-400" },
                  { label: "Lodging", value: plan.costs.lodging_usd, icon: Hotel, color: "text-indigo-400" },
                  { label: "Dining", value: plan.costs.food_usd, icon: Utensils, color: "text-amber-400" },
                  { label: "Activities", value: plan.costs.activities_usd, icon: Activity, color: "text-emerald-400" },
                  { label: "Contingency", value: plan.costs.contingency_usd, icon: DollarSign, color: "text-slate-300" },
                ].map((item) => {
                  const Icon = item.icon;
                  return (
                    <div key={item.label} className="rounded-xl border border-slate-800 bg-slate-900/70 p-3">
                      <div className="flex items-center gap-1.5 text-[11px] text-slate-400">
                        <Icon className={`h-3.5 w-3.5 ${item.color}`} />
                        <span>{item.label}</span>
                      </div>
                      <div className="mt-1 font-mono text-sm font-bold text-white">
                        ${item.value.toLocaleString()}
                      </div>
                    </div>
                  );
                })}
              </div>

              <ul className="mt-4 space-y-1 text-[11px] text-slate-400">
                {plan.costs.assumptions.map((a, i) => (
                  <li key={i}>• {a}</li>
                ))}
              </ul>
            </div>

            {/* Route Legs Table */}
            <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
              <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
                Route Legs ({plan.route.legs.length})
              </h4>
              <p className="mb-3 text-[11px] text-slate-400">{plan.route.route_notes}</p>
              <div className="space-y-2">
                {plan.route.legs.map((leg, idx) => (
                  <div
                    key={idx}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-800/80 bg-slate-900/60 px-3 py-2 text-xs"
                  >
                    <span className="text-slate-200">
                      <span className="mr-2 font-mono text-slate-500">#{idx + 1}</span>
                      {leg.from_label} → {leg.to_label}
                    </span>
                    <span className="font-mono text-[11px] text-sky-300">
                      {leg.distance_km.toFixed(1)} km · {leg.duration_minutes} min
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeTab === "agents" && (
          <div className="space-y-3">
            {plan.agent_trace.map((step, idx) => (
              <div
                key={idx}
                className="flex items-start justify-between gap-3 rounded-xl border border-slate-800 bg-slate-950/70 p-3.5"
              >
                <div className="flex items-start gap-3">
                  <CheckCircle2
                    className={`mt-0.5 h-4 w-4 shrink-0 ${
                      step.status === "completed" ? "text-emerald-400" : "text-amber-400"
                    }`}
                  />
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-semibold text-white">{step.agent_name}</span>
                      <span className="rounded-md border border-slate-700 bg-slate-900 px-2 py-0.5 font-mono text-[10px] text-sky-300">
                        {step.engine}
                      </span>
                    </div>
                    <div className="text-[11px] text-slate-400">{step.role}</div>
                    <p className="mt-1 text-xs text-slate-200">{step.summary}</p>
                  </div>
                </div>
                <span className="shrink-0 font-mono text-[11px] text-slate-400">
                  {step.latency_ms} ms
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
