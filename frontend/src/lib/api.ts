import type {
  ModifyItineraryResponse,
  PlanTripRequest,
  SavedTripDetail,
  SavedTripSummary,
  SystemStatus,
  TokenResponse,
  TripPlanResponse,
  User,
  UserPreferences,
} from "@/types/travel";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });
  } catch {
    throw new ApiError(
      `Cannot reach backend API at ${API_BASE}. Make sure the FastAPI server is running.`,
      0
    );
  }

  if (res.status === 204) {
    return undefined as T;
  }

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail =
      typeof data?.detail === "string"
        ? data.detail
        : Array.isArray(data?.detail)
          ? data.detail.map((d: { msg?: string }) => d.msg).join(", ")
          : `Request failed with status ${res.status}`;
    throw new ApiError(detail, res.status);
  }

  return data as T;
}

export const api = {
  getHealth: () => request<SystemStatus>("/api/health"),

  // Auth
  register: (payload: { email: string; full_name: string; password: string }) =>
    request<TokenResponse>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  login: (payload: { email: string; password: string }) =>
    request<TokenResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  demoLogin: () =>
    request<TokenResponse>("/api/auth/demo-login", {
      method: "POST",
    }),

  getMe: (token: string) => request<User>("/api/auth/me", {}, token),

  updatePreferences: (prefs: UserPreferences, token: string) =>
    request<User>(
      "/api/auth/preferences",
      { method: "PATCH", body: JSON.stringify(prefs) },
      token
    ),

  // Planner
  generatePlan: (payload: PlanTripRequest, token?: string | null) =>
    request<TripPlanResponse>(
      "/api/planner/generate",
      { method: "POST", body: JSON.stringify(payload) },
      token
    ),

  modifyItinerary: (
    payload: { instruction: string; current_plan: TripPlanResponse; trip_id?: string | null },
    token?: string | null
  ) =>
    request<ModifyItineraryResponse>(
      "/api/planner/modify",
      { method: "POST", body: JSON.stringify(payload) },
      token
    ),

  // Saved Trips
  listTrips: (token: string) => request<SavedTripSummary[]>("/api/trips", {}, token),

  saveTrip: (
    payload: { title: string; plan: TripPlanResponse; status?: "planned" | "active" | "completed" },
    token: string
  ) =>
    request<SavedTripDetail>(
      "/api/trips",
      { method: "POST", body: JSON.stringify(payload) },
      token
    ),

  getTrip: (tripId: string, token: string) =>
    request<SavedTripDetail>(`/api/trips/${tripId}`, {}, token),

  updateTrip: (
    tripId: string,
    payload: {
      title?: string;
      status?: "planned" | "active" | "completed";
      plan?: TripPlanResponse;
      change_summary?: string;
    },
    token: string
  ) =>
    request<SavedTripDetail>(
      `/api/trips/${tripId}`,
      { method: "PATCH", body: JSON.stringify(payload) },
      token
    ),

  restoreVersion: (tripId: string, versionNumber: number, token: string) =>
    request<SavedTripDetail>(
      `/api/trips/${tripId}/restore/${versionNumber}`,
      { method: "POST" },
      token
    ),

  deleteTrip: (tripId: string, token: string) =>
    request<void>(`/api/trips/${tripId}`, { method: "DELETE" }, token),
};
