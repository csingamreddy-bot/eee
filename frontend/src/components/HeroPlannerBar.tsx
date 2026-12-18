"use client";

import { useState } from "react";
import {
  ChevronDown,
  ChevronUp,
  Loader2,
  Navigation,
  SlidersHorizontal,
  Sparkles,
} from "lucide-react";
import type { PlanTripRequest } from "@/types/travel";

interface HeroPlannerBarProps {
  loading: boolean;
  onGenerate: (req: PlanTripRequest) => Promise<void>;
}

const EXAMPLE_PROMPTS = [
  "5-day Pacific Coast road trip from San Francisco to San Diego on a $1,800 budget for photography & seafood",
  "4-day Golden Triangle cultural & food tour from New Delhi to Jaipur via Agra for 2 travelers",
  "3-day scenic fall foliage loop from Burlington to Bar Harbor with mountain passes and local cider",
  "4-day Southwest canyon adventure from Las Vegas to Grand Canyon with Sedona red rocks",
];

const INTEREST_OPTIONS = [
  "scenic",
  "food",
  "adventure",
  "culture",
  "photography",
  "relaxation",
];

export function HeroPlannerBar({ loading, onGenerate }: HeroPlannerBarProps) {
  const [prompt, setPrompt] = useState(EXAMPLE_PROMPTS[0]);
  const [showFilters, setShowFilters] = useState(false);

  const [origin, setOrigin] = useState("");
  const [destination, setDestination] = useState("");
  const [days, setDays] = useState("");
  const [budget, setBudget] = useState("");
  const [travelers, setTravelers] = useState("");
  const [pace, setPace] = useState<"" | "relaxed" | "balanced" | "packed">("");
  const [interests, setInterests] = useState<string[]>([]);

  const toggleInterest = (item: string) => {
    setInterests((prev) =>
      prev.includes(item) ? prev.filter((x) => x !== item) : [...prev, item]
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prompt.trim() || loading) return;

    const payload: PlanTripRequest = {
      prompt: prompt.trim(),
    };
    if (origin.trim()) payload.origin_override = origin.trim();
    if (destination.trim()) payload.destination_override = destination.trim();
    if (days && Number(days) >= 1) payload.duration_days_override = Number(days);
    if (budget && Number(budget) >= 100) payload.budget_usd_override = Number(budget);
    if (travelers && Number(travelers) >= 1) payload.travelers_override = Number(travelers);
    if (pace) payload.pace_override = pace;
    if (interests.length > 0) payload.interests_override = interests;

    await onGenerate(payload);
  };

  return (
    <section className="rounded-2xl border border-slate-800/90 bg-slate-900/75 p-4 shadow-2xl backdrop-blur-xl sm:p-6">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-lg font-bold tracking-tight text-white sm:text-xl">
            Describe your dream road trip or destination in plain English
          </h1>
          <p className="text-xs text-slate-400">
            Our multi-agent pipeline extracts intent, discovers Maps POIs, optimizes your route, and builds a costed day-by-day schedule.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowFilters((v) => !v)}
          className="flex items-center gap-1.5 rounded-xl border border-slate-700/80 bg-slate-950/70 px-3 py-1.5 text-xs font-medium text-slate-300 transition hover:border-brand-400/50 hover:text-white"
        >
          <SlidersHorizontal className="h-3.5 w-3.5 text-brand-400" />
          <span>Structured Overrides</span>
          {showFilters ? (
            <ChevronUp className="h-3.5 w-3.5" />
          ) : (
            <ChevronDown className="h-3.5 w-3.5" />
          )}
        </button>
      </div>

      <form onSubmit={handleSubmit} className="space-y-3">
        <div className="flex flex-col gap-3 sm:flex-row">
          <div className="relative flex-1">
            <Navigation className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-brand-400" />
            <textarea
              rows={2}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="e.g., Plan a 5-day road trip from San Francisco to San Diego with coastal viewpoints, seafood stops, and a $1,800 budget..."
              className="w-full resize-none rounded-xl border border-slate-700/80 bg-slate-950/90 py-2.5 pl-10 pr-4 text-sm text-white placeholder-slate-500 transition focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/25"
            />
          </div>
          <button
            type="submit"
            disabled={loading || !prompt.trim()}
            className="flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-brand-500 to-blue-600 px-6 py-3 text-sm font-semibold text-white shadow-lg shadow-brand-500/25 transition hover:from-brand-400 hover:to-blue-500 disabled:cursor-not-allowed disabled:opacity-50 sm:min-w-[190px]"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>Planning Route...</span>
              </>
            ) : (
              <>
                <Sparkles className="h-4 w-4" />
                <span>Plan with AI Agents</span>
              </>
            )}
          </button>
        </div>

        {/* Quick Example Chips */}
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
            Try:
          </span>
          {EXAMPLE_PROMPTS.map((example, idx) => (
            <button
              key={idx}
              type="button"
              onClick={() => setPrompt(example)}
              className="max-w-[280px] truncate rounded-full border border-slate-800 bg-slate-950/70 px-3 py-1 text-[11px] text-slate-300 transition hover:border-brand-400/50 hover:text-white"
              title={example}
            >
              {example}
            </button>
          ))}
        </div>

        {/* Collapsible Structured Overrides */}
        {showFilters && (
          <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-800 bg-slate-950/70 p-4 sm:grid-cols-2 lg:grid-cols-6">
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-400">
                Origin Override
              </label>
              <input
                type="text"
                value={origin}
                onChange={(e) => setOrigin(e.target.value)}
                placeholder="Auto from prompt"
                className="w-full rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-xs text-white placeholder-slate-500 focus:border-brand-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-400">
                Destination Override
              </label>
              <input
                type="text"
                value={destination}
                onChange={(e) => setDestination(e.target.value)}
                placeholder="Auto from prompt"
                className="w-full rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-xs text-white placeholder-slate-500 focus:border-brand-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-400">
                Days (1-21)
              </label>
              <input
                type="number"
                min={1}
                max={21}
                value={days}
                onChange={(e) => setDays(e.target.value)}
                placeholder="Auto"
                className="w-full rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-xs text-white placeholder-slate-500 focus:border-brand-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-400">
                Budget (USD)
              </label>
              <input
                type="number"
                min={100}
                step={50}
                value={budget}
                onChange={(e) => setBudget(e.target.value)}
                placeholder="Auto"
                className="w-full rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-xs text-white placeholder-slate-500 focus:border-brand-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-400">
                Travelers
              </label>
              <input
                type="number"
                min={1}
                max={20}
                value={travelers}
                onChange={(e) => setTravelers(e.target.value)}
                placeholder="Auto"
                className="w-full rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-xs text-white placeholder-slate-500 focus:border-brand-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-400">
                Pace
              </label>
              <select
                value={pace}
                onChange={(e) =>
                  setPace(e.target.value as "" | "relaxed" | "balanced" | "packed")
                }
                className="w-full rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-xs text-white focus:border-brand-500 focus:outline-none"
              >
                <option value="">Auto</option>
                <option value="relaxed">Relaxed</option>
                <option value="balanced">Balanced</option>
                <option value="packed">Packed</option>
              </select>
            </div>

            <div className="sm:col-span-2 lg:col-span-6">
              <div className="flex flex-wrap items-center gap-2 pt-1">
                <span className="text-[11px] font-medium text-slate-400">
                  Interests Override:
                </span>
                {INTEREST_OPTIONS.map((item) => {
                  const active = interests.includes(item);
                  return (
                    <button
                      key={item}
                      type="button"
                      onClick={() => toggleInterest(item)}
                      className={`rounded-full border px-2.5 py-0.5 text-[11px] capitalize transition ${
                        active
                          ? "border-brand-400 bg-brand-500/20 text-brand-300"
                          : "border-slate-800 bg-slate-900 text-slate-400 hover:border-slate-600"
                      }`}
                    >
                      {item}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        )}
      </form>
    </section>
  );
}
