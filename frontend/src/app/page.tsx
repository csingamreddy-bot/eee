"use client";

import { useCallback, useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, X } from "lucide-react";
import { AuthModal } from "@/components/AuthModal";
import { ConversationalEditor } from "@/components/ConversationalEditor";
import { HeroPlannerBar } from "@/components/HeroPlannerBar";
import { InteractiveMap } from "@/components/InteractiveMap";
import { ItineraryWorkspace } from "@/components/ItineraryWorkspace";
import { Navbar } from "@/components/Navbar";
import { SavedTripsDrawer } from "@/components/SavedTripsDrawer";
import { api, ApiError } from "@/lib/api";
import type {
  ItineraryVersion,
  PlanTripRequest,
  SavedTripSummary,
  StopItem,
  SystemStatus,
  TokenResponse,
  TripMessage,
  TripPlanResponse,
  User,
} from "@/types/travel";

const TOKEN_STORAGE_KEY = "google_maps_ai_jwt";

export default function HomePage() {
  const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);

  const [plan, setPlan] = useState<TripPlanResponse | null>(null);
  const [activeTripId, setActiveTripId] = useState<string | null>(null);
  const [activeVersions, setActiveVersions] = useState<ItineraryVersion[]>([]);
  const [messages, setMessages] = useState<TripMessage[]>([]);
  const [savedTrips, setSavedTrips] = useState<SavedTripSummary[]>([]);

  const [selectedDay, setSelectedDay] = useState<number | "all">("all");
  const [focusedStopId, setFocusedStopId] = useState<string | null>(null);

  const [planning, setPlanning] = useState(false);
  const [modifying, setModifying] = useState(false);
  const [loadingTrips, setLoadingTrips] = useState(false);

  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [toast, setToast] = useState<{ type: "success" | "error"; text: string } | null>(
    null
  );

  const showToast = useCallback((type: "success" | "error", text: string) => {
    setToast({ type, text });
  }, []);

  const refreshSavedTrips = useCallback(async (authToken: string) => {
    setLoadingTrips(true);
    try {
      const list = await api.listTrips(authToken);
      setSavedTrips(list);
    } catch {
      // ignore background load failure if session expired
    } finally {
      setLoadingTrips(false);
    }
  }, []);

  // Bootstrap health, persisted session, and initial interactive plan
  useEffect(() => {
    api
      .getHealth()
      .then(setSystemStatus)
      .catch(() => setSystemStatus(null));

    const stored = typeof window !== "undefined" ? localStorage.getItem(TOKEN_STORAGE_KEY) : null;
    if (stored) {
      api
        .getMe(stored)
        .then((u) => {
          setToken(stored);
          setUser(u);
          refreshSavedTrips(stored);
        })
        .catch(() => {
          localStorage.removeItem(TOKEN_STORAGE_KEY);
        });
    }

    // Generate an initial showcase itinerary so the workspace is immediately interactive
    setPlanning(true);
    api
      .generatePlan({
        prompt:
          "5-day Pacific Coast road trip from San Francisco to San Diego on a $1,800 budget for photography & seafood",
      })
      .then((initialPlan) => {
        setPlan(initialPlan);
        setMessages([
          {
            id: "welcome-msg",
            role: "assistant",
            content:
              "Your itinerary is plotted on the map! Ask me to swap stops, adjust your budget, extend days, or change the pace.",
            changes_summary: [],
            data_source: initialPlan.data_source,
            created_at: new Date().toISOString(),
          },
        ]);
      })
      .catch((err) => {
        showToast(
          "error",
          err instanceof ApiError ? err.message : "Could not reach planner backend."
        );
      })
      .finally(() => setPlanning(false));
  }, [refreshSavedTrips, showToast]);

  const handleAuthSuccess = (auth: TokenResponse) => {
    setToken(auth.access_token);
    setUser(auth.user);
    localStorage.setItem(TOKEN_STORAGE_KEY, auth.access_token);
    refreshSavedTrips(auth.access_token);
    showToast("success", `Signed in as ${auth.user.full_name}`);
  };

  const handleLogout = () => {
    setToken(null);
    setUser(null);
    setSavedTrips([]);
    setActiveTripId(null);
    setActiveVersions([]);
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    showToast("success", "Signed out.");
  };

  const handleGenerate = async (req: PlanTripRequest) => {
    setPlanning(true);
    setFocusedStopId(null);
    setSelectedDay("all");
    try {
      const result = await api.generatePlan(req, token);
      setPlan(result);
      setActiveTripId(null);
      setActiveVersions([]);
      setMessages([
        {
          id: `init-${Date.now()}`,
          role: "assistant",
          content: `Generated "${result.title}". Use the chat below to refine any day, stop, or budget target.`,
          changes_summary: [],
          data_source: result.data_source,
          created_at: new Date().toISOString(),
        },
      ]);
      showToast("success", `Planned ${result.intent.duration_days}-day itinerary.`);
    } catch (err) {
      showToast(
        "error",
        err instanceof ApiError ? err.message : "Failed to generate trip plan."
      );
    } finally {
      setPlanning(false);
    }
  };

  const handleModify = async (instruction: string) => {
    if (!plan) return;
    setModifying(true);
    const optimisticUserMsg: TripMessage = {
      id: `usr-${Date.now()}`,
      role: "user",
      content: instruction,
      changes_summary: [],
      data_source: plan.data_source,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUserMsg]);

    try {
      const res = await api.modifyItinerary(
        {
          instruction,
          current_plan: plan,
          trip_id: activeTripId,
        },
        token
      );
      setPlan(res.updated_plan);
      setMessages((prev) => [
        ...prev,
        {
          id: `ast-${Date.now()}`,
          role: "assistant",
          content: res.assistant_reply,
          changes_summary: res.changes_applied,
          data_source: res.data_source,
          created_at: new Date().toISOString(),
        },
      ]);
      if (activeTripId && token) {
        const detail = await api.getTrip(activeTripId, token);
        setActiveVersions(detail.versions);
        refreshSavedTrips(token);
      }
      showToast("success", "Itinerary updated and map recalculated.");
    } catch (err) {
      showToast(
        "error",
        err instanceof ApiError ? err.message : "Failed to apply modification."
      );
    } finally {
      setModifying(false);
    }
  };

  const handleSaveTrip = async () => {
    if (!plan) return;
    if (!token) {
      setAuthModalOpen(true);
      showToast("error", "Please sign in first to save trips to your account.");
      return;
    }
    try {
      if (activeTripId) {
        const updated = await api.updateTrip(
          activeTripId,
          {
            plan,
            change_summary: "Saved snapshot from planner workspace",
          },
          token
        );
        setActiveVersions(updated.versions);
        refreshSavedTrips(token);
        showToast("success", `Saved new snapshot for "${updated.title}".`);
      } else {
        const created = await api.saveTrip({ title: plan.title, plan }, token);
        setActiveTripId(created.id);
        setActiveVersions(created.versions);
        setMessages(created.messages);
        refreshSavedTrips(token);
        showToast("success", `Saved "${created.title}" to your trips.`);
      }
    } catch (err) {
      showToast("error", err instanceof ApiError ? err.message : "Could not save trip.");
    }
  };

  const handleSelectSavedTrip = async (tripId: string) => {
    if (!token) return;
    try {
      const detail = await api.getTrip(tripId, token);
      setPlan(detail.itinerary_data);
      setActiveTripId(detail.id);
      setActiveVersions(detail.versions);
      setMessages(detail.messages);
      setSelectedDay("all");
      setFocusedStopId(null);
      setDrawerOpen(false);
      showToast("success", `Loaded "${detail.title}".`);
    } catch (err) {
      showToast("error", err instanceof ApiError ? err.message : "Could not load trip.");
    }
  };

  const handleDeleteTrip = async (tripId: string) => {
    if (!token) return;
    try {
      await api.deleteTrip(tripId, token);
      if (activeTripId === tripId) {
        setActiveTripId(null);
        setActiveVersions([]);
      }
      refreshSavedTrips(token);
      showToast("success", "Trip deleted.");
    } catch (err) {
      showToast("error", err instanceof ApiError ? err.message : "Could not delete trip.");
    }
  };

  const handleUpdateStatus = async (
    tripId: string,
    status: "planned" | "active" | "completed"
  ) => {
    if (!token) return;
    try {
      await api.updateTrip(tripId, { status }, token);
      refreshSavedTrips(token);
    } catch (err) {
      showToast("error", err instanceof ApiError ? err.message : "Status update failed.");
    }
  };

  const handleRestoreVersion = async (tripId: string, versionNumber: number) => {
    if (!token) return;
    try {
      const detail = await api.restoreVersion(tripId, versionNumber, token);
      setPlan(detail.itinerary_data);
      setActiveVersions(detail.versions);
      setMessages(detail.messages);
      refreshSavedTrips(token);
      showToast("success", `Restored itinerary to v${versionNumber}.`);
    } catch (err) {
      showToast("error", err instanceof ApiError ? err.message : "Restore failed.");
    }
  };

  const handleFocusStop = (stop: StopItem) => {
    setFocusedStopId(stop.id);
  };

  const handleExportJson = () => {
    if (!plan) return;
    const blob = new Blob([JSON.stringify(plan, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${plan.title.toLowerCase().replace(/[^a-z0-9]+/g, "-")}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="min-h-screen flex flex-col">
      <Navbar
        systemStatus={systemStatus}
        user={user}
        savedCount={savedTrips.length}
        onOpenAuth={() => setAuthModalOpen(true)}
        onLogout={handleLogout}
        onOpenSavedTrips={() => setDrawerOpen(true)}
      />

      {/* Toast Notification */}
      {toast && (
        <div className="fixed bottom-4 right-4 z-50 flex max-w-sm items-center gap-2.5 rounded-xl border border-slate-700 bg-slate-900/95 px-4 py-3 text-xs shadow-2xl backdrop-blur-md">
          {toast.type === "success" ? (
            <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
          ) : (
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
          )}
          <span className="text-slate-100">{toast.text}</span>
          <button
            type="button"
            onClick={() => setToast(null)}
            className="ml-2 text-slate-400 hover:text-white"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      <main className="mx-auto w-full max-w-[1600px] flex-1 space-y-5 px-4 py-5 sm:px-6">
        <HeroPlannerBar loading={planning} onGenerate={handleGenerate} />

        {plan ? (
          <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
            {/* Left: Itinerary, Destinations, Costs, Agent Pipeline */}
            <div className="xl:col-span-7">
              <ItineraryWorkspace
                plan={plan}
                selectedDay={selectedDay}
                focusedStopId={focusedStopId}
                modifying={modifying}
                isSavedTrip={Boolean(activeTripId)}
                onSelectDay={(day) => {
                  setSelectedDay(day);
                  setFocusedStopId(null);
                }}
                onFocusStop={handleFocusStop}
                onQuickModify={handleModify}
                onSaveTrip={handleSaveTrip}
                onExportJson={handleExportJson}
              />
            </div>

            {/* Right: Interactive Map + Conversational AI Editor */}
            <div className="space-y-5 xl:col-span-5">
              <InteractiveMap
                plan={plan}
                selectedDay={selectedDay}
                onChangeSelectedDay={(day) => {
                  setSelectedDay(day);
                  setFocusedStopId(null);
                }}
                focusedStopId={focusedStopId}
                onSelectStop={handleFocusStop}
              />
              <ConversationalEditor
                messages={messages}
                loading={modifying}
                onSendInstruction={handleModify}
              />
            </div>
          </div>
        ) : (
          <div className="flex min-h-[420px] flex-col items-center justify-center rounded-2xl border border-dashed border-slate-800 bg-slate-900/40 p-8 text-center">
            <p className="text-sm font-medium text-slate-300">
              {planning
                ? "Multi-agent system is analyzing your route and building your itinerary..."
                : "Enter a destination or road trip prompt above to get started."}
            </p>
          </div>
        )}
      </main>

      <AuthModal
        isOpen={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
        onSuccess={handleAuthSuccess}
      />

      <SavedTripsDrawer
        isOpen={drawerOpen}
        trips={savedTrips}
        activeTripId={activeTripId}
        activeVersions={activeVersions}
        loading={loadingTrips}
        isAuthenticated={Boolean(token)}
        onClose={() => setDrawerOpen(false)}
        onOpenAuth={() => setAuthModalOpen(true)}
        onSelectTrip={handleSelectSavedTrip}
        onDeleteTrip={handleDeleteTrip}
        onUpdateStatus={handleUpdateStatus}
        onRestoreVersion={handleRestoreVersion}
      />
    </div>
  );
}
