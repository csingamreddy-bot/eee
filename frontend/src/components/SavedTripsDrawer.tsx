"use client";

import {
  BookmarkCheck,
  Calendar,
  FolderOpen,
  History,
  Loader2,
  Trash2,
  X,
} from "lucide-react";
import type { ItineraryVersion, SavedTripSummary } from "@/types/travel";

interface SavedTripsDrawerProps {
  isOpen: boolean;
  trips: SavedTripSummary[];
  activeTripId: string | null;
  activeVersions: ItineraryVersion[];
  loading: boolean;
  isAuthenticated: boolean;
  onClose: () => void;
  onOpenAuth: () => void;
  onSelectTrip: (tripId: string) => Promise<void>;
  onDeleteTrip: (tripId: string) => Promise<void>;
  onUpdateStatus: (tripId: string, status: "planned" | "active" | "completed") => Promise<void>;
  onRestoreVersion: (tripId: string, versionNumber: number) => Promise<void>;
}

export function SavedTripsDrawer({
  isOpen,
  trips,
  activeTripId,
  activeVersions,
  loading,
  isAuthenticated,
  onClose,
  onOpenAuth,
  onSelectTrip,
  onDeleteTrip,
  onUpdateStatus,
  onRestoreVersion,
}: SavedTripsDrawerProps) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-sm">
      <div className="flex h-full w-full max-w-md flex-col border-l border-slate-800 bg-slate-950 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <div className="flex items-center gap-2">
            <BookmarkCheck className="h-5 w-5 text-brand-400" />
            <h2 className="text-base font-bold text-white">Saved Trips & Versions</h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto p-5">
          {!isAuthenticated ? (
            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 text-center">
              <p className="text-sm font-medium text-slate-200">
                Sign in to manage saved trips
              </p>
              <p className="mt-1 text-xs text-slate-400">
                Store road trips in PostgreSQL/SQLite, keep conversational edit history, and restore earlier itinerary versions.
              </p>
              <button
                type="button"
                onClick={() => {
                  onClose();
                  onOpenAuth();
                }}
                className="mt-4 rounded-xl bg-brand-500 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-400"
              >
                Sign In or Demo Login
              </button>
            </div>
          ) : loading ? (
            <div className="flex items-center justify-center py-12 text-slate-400">
              <Loader2 className="mr-2 h-5 w-5 animate-spin" />
              <span className="text-xs">Loading saved trips...</span>
            </div>
          ) : trips.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-800 p-6 text-center text-xs text-slate-400">
              No saved trips yet. Generate an itinerary and click &ldquo;Save Trip&rdquo;.
            </div>
          ) : (
            <div className="space-y-3">
              {trips.map((trip) => {
                const isActive = trip.id === activeTripId;
                return (
                  <div
                    key={trip.id}
                    className={`rounded-xl border p-4 transition ${
                      isActive
                        ? "border-brand-400 bg-brand-500/10"
                        : "border-slate-800 bg-slate-900/75"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <h3 className="text-sm font-bold text-white">{trip.title}</h3>
                        <p className="mt-0.5 text-xs text-slate-400">
                          {trip.origin} → {trip.destination}
                        </p>
                      </div>
                      <select
                        value={trip.status}
                        onChange={(e) =>
                          onUpdateStatus(
                            trip.id,
                            e.target.value as "planned" | "active" | "completed"
                          )
                        }
                        className="rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-[11px] text-slate-200 focus:border-brand-500 focus:outline-none"
                      >
                        <option value="planned">Planned</option>
                        <option value="active">Active</option>
                        <option value="completed">Completed</option>
                      </select>
                    </div>

                    <div className="mt-2 flex flex-wrap items-center gap-3 font-mono text-[11px] text-slate-400">
                      <span className="flex items-center gap-1">
                        <Calendar className="h-3 w-3" />
                        {trip.duration_days}d
                      </span>
                      <span>${trip.budget_usd.toLocaleString()}</span>
                      <span>{trip.data_source === "real_api" ? "Live API" : "Demo"}</span>
                    </div>

                    <div className="mt-3 flex items-center justify-between gap-2">
                      <button
                        type="button"
                        onClick={() => onSelectTrip(trip.id)}
                        className="flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-slate-800 py-1.5 text-xs font-semibold text-white transition hover:bg-brand-500"
                      >
                        <FolderOpen className="h-3.5 w-3.5" />
                        <span>{isActive ? "Currently Open" : "Open in Planner"}</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => onDeleteTrip(trip.id)}
                        className="rounded-lg border border-slate-800 p-1.5 text-slate-400 transition hover:border-rose-500/50 hover:text-rose-300"
                        title="Delete trip"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {/* Active Trip Version History */}
          {isAuthenticated && activeTripId && activeVersions.length > 0 && (
            <div className="border-t border-slate-800 pt-4">
              <div className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
                <History className="h-3.5 w-3.5 text-brand-400" />
                <span>Active Trip Version History</span>
              </div>
              <div className="space-y-2">
                {activeVersions.map((ver) => (
                  <div
                    key={ver.id}
                    className="flex items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-900/60 px-3 py-2 text-xs"
                  >
                    <div>
                      <div className="font-mono text-[11px] font-bold text-sky-300">
                        v{ver.version_number}
                      </div>
                      <div className="text-[11px] text-slate-300">{ver.summary}</div>
                    </div>
                    <button
                      type="button"
                      onClick={() => onRestoreVersion(activeTripId, ver.version_number)}
                      className="shrink-0 rounded-lg border border-slate-700 px-2 py-1 text-[11px] text-slate-200 hover:border-brand-400 hover:text-white"
                    >
                      Restore
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
