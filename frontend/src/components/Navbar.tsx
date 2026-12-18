"use client";

import { useState } from "react";
import {
  BookmarkCheck,
  Compass,
  Cpu,
  Database,
  LogOut,
  MapPin,
  ShieldCheck,
  Sparkles,
  User as UserIcon,
  X,
} from "lucide-react";
import type { SystemStatus, User } from "@/types/travel";

interface NavbarProps {
  systemStatus: SystemStatus | null;
  user: User | null;
  savedCount: number;
  onOpenAuth: () => void;
  onLogout: () => void;
  onOpenSavedTrips: () => void;
}

export function Navbar({
  systemStatus,
  user,
  savedCount,
  onOpenAuth,
  onLogout,
  onOpenSavedTrips,
}: NavbarProps) {
  const [showStatusDetails, setShowStatusDetails] = useState(false);

  const isLive = systemStatus?.mode === "real_api";

  return (
    <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-slate-950/85 backdrop-blur-xl">
      <div className="mx-auto flex max-w-[1600px] items-center justify-between gap-4 px-4 py-3 sm:px-6">
        {/* Brand */}
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-brand-500 via-blue-500 to-emerald-500 shadow-lg shadow-brand-500/25">
            <Compass className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-base font-bold tracking-tight text-white sm:text-lg">
                Google Maps AI
              </span>
              <span className="hidden rounded-full border border-brand-400/30 bg-brand-500/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-brand-400 sm:inline-block">
                ADK + Maps MCP
              </span>
            </div>
            <p className="hidden text-xs text-slate-400 md:block">
              Agent-Based Travel Planning & Road Trip Intelligence
            </p>
          </div>
        </div>

        {/* Right Controls */}
        <div className="flex items-center gap-2 sm:gap-3">
          {/* Runtime Mode Pill */}
          <div className="relative">
            <button
              type="button"
              onClick={() => setShowStatusDetails((v) => !v)}
              className={`flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-medium transition ${
                isLive
                  ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300 hover:bg-emerald-500/20"
                  : "border-amber-500/40 bg-amber-500/10 text-amber-300 hover:bg-amber-500/20"
              }`}
              title="Inspect active AI, Maps, MCP, and Database runtime status"
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  isLive ? "bg-emerald-400 animate-pulse" : "bg-amber-400"
                }`}
              />
              <span>{isLive ? "Live API Mode" : "Demo Mode"}</span>
            </button>

            {showStatusDetails && (
              <div className="absolute right-0 mt-2 w-80 rounded-2xl border border-slate-700/80 bg-slate-900/95 p-4 shadow-2xl backdrop-blur-xl">
                <div className="mb-3 flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                    System Runtime Diagnostics
                  </span>
                  <button
                    type="button"
                    onClick={() => setShowStatusDetails(false)}
                    className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>

                {systemStatus ? (
                  <div className="space-y-2.5 text-xs">
                    <div className="flex items-start gap-2.5 rounded-xl bg-slate-950/70 p-2.5">
                      <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-brand-400" />
                      <div>
                        <div className="font-medium text-slate-200">AI Orchestrator</div>
                        <div className="text-slate-400">{systemStatus.ai_engine}</div>
                      </div>
                    </div>
                    <div className="flex items-start gap-2.5 rounded-xl bg-slate-950/70 p-2.5">
                      <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                      <div>
                        <div className="font-medium text-slate-200">Maps & MCP</div>
                        <div className="text-slate-400">
                          {systemStatus.maps_engine} ({systemStatus.maps_mcp_mode})
                        </div>
                      </div>
                    </div>
                    <div className="flex items-start gap-2.5 rounded-xl bg-slate-950/70 p-2.5">
                      <Database className="mt-0.5 h-4 w-4 shrink-0 text-sky-400" />
                      <div>
                        <div className="font-medium text-slate-200">Persistence</div>
                        <div className="text-slate-400">
                          {systemStatus.database_dialect.toUpperCase()} ·{" "}
                          {systemStatus.database_connected ? "Connected" : "Disconnected"}
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center justify-between rounded-xl border border-slate-800 px-2.5 py-2 text-[11px] text-slate-400">
                      <span className="flex items-center gap-1.5">
                        <Cpu className="h-3.5 w-3.5" /> API Keys
                      </span>
                      <span>
                        Gemini: {systemStatus.gemini_configured ? "Set" : "Demo"} · Maps:{" "}
                        {systemStatus.google_maps_configured ? "Set" : "Demo"}
                      </span>
                    </div>
                  </div>
                ) : (
                  <p className="text-xs text-rose-300">
                    Backend unreachable. Ensure FastAPI is running on port 8000.
                  </p>
                )}
              </div>
            )}
          </div>

          {/* Saved Trips Drawer Trigger */}
          <button
            type="button"
            onClick={onOpenSavedTrips}
            className="flex items-center gap-2 rounded-xl border border-slate-700/80 bg-slate-900/90 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-brand-400/50 hover:bg-slate-800"
          >
            <BookmarkCheck className="h-4 w-4 text-brand-400" />
            <span className="hidden sm:inline">Saved Trips</span>
            <span className="rounded-md bg-slate-800 px-1.5 py-0.5 font-mono text-[11px] text-slate-300">
              {savedCount}
            </span>
          </button>

          {/* Auth Controls */}
          {user ? (
            <div className="flex items-center gap-2 rounded-xl border border-slate-700/80 bg-slate-900/90 py-1 pl-2.5 pr-1.5">
              <div className="flex h-6 w-6 items-center justify-center rounded-full bg-brand-500/20 text-brand-400">
                <UserIcon className="h-3.5 w-3.5" />
              </div>
              <span className="hidden max-w-[120px] truncate text-xs font-medium text-slate-200 sm:inline">
                {user.full_name}
              </span>
              <button
                type="button"
                onClick={onLogout}
                title="Sign out"
                className="rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-800 hover:text-rose-300"
              >
                <LogOut className="h-3.5 w-3.5" />
              </button>
            </div>
          ) : (
            <button
              type="button"
              onClick={onOpenAuth}
              className="flex items-center gap-1.5 rounded-xl bg-brand-500 px-3.5 py-1.5 text-xs font-semibold text-white shadow-md shadow-brand-500/25 transition hover:bg-brand-400"
            >
              <ShieldCheck className="h-3.5 w-3.5" />
              <span>Sign In</span>
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
