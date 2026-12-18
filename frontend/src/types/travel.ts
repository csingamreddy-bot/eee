export type DataSourceType = "real_api" | "demo_mode";

export interface SystemStatus {
  status: string;
  app_name: string;
  mode: DataSourceType;
  ai_engine: string;
  maps_engine: string;
  maps_mcp_mode: string;
  database_dialect: string;
  database_connected: boolean;
  gemini_configured: boolean;
  google_maps_configured: boolean;
}

export interface UserPreferences {
  currency: string;
  pace: "relaxed" | "balanced" | "packed";
  vehicle_type: string;
  fuel_mpg: number;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  preferences: UserPreferences;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface GeoPoint {
  lat: number;
  lng: number;
  label: string;
  formatted_address: string;
}

export interface PlaceRecommendation {
  id: string;
  name: string;
  category: string;
  description: string;
  location: GeoPoint;
  rating: number;
  estimated_cost_usd: number;
  recommended_duration_hours: number;
  best_time_of_day: "morning" | "afternoon" | "evening" | "anytime";
  tags: string[];
  data_source: DataSourceType;
}

export type StopCategory =
  | "scenic"
  | "food"
  | "culture"
  | "adventure"
  | "lodging"
  | "landmark"
  | "transit"
  | "shopping";

export interface StopItem {
  id: string;
  day_number: number;
  order_index: number;
  name: string;
  category: StopCategory;
  time_slot: string;
  duration_hours: number;
  description: string;
  address: string;
  location: GeoPoint;
  estimated_cost_usd: number;
  travel_notes: string;
  distance_from_prev_km: number;
  drive_time_from_prev_min: number;
}

export interface DayPlan {
  day_number: number;
  title: string;
  summary: string;
  overnight_city: string;
  total_distance_km: number;
  total_drive_minutes: number;
  estimated_day_cost_usd: number;
  stops: StopItem[];
}

export interface RouteLeg {
  from_label: string;
  to_label: string;
  distance_km: number;
  duration_minutes: number;
  polyline_points: [number, number][];
}

export interface RouteSummary {
  origin: GeoPoint;
  destination: GeoPoint;
  total_distance_km: number;
  total_distance_miles: number;
  total_drive_hours: number;
  legs: RouteLeg[];
  polyline_points: [number, number][];
  route_notes: string;
  data_source: DataSourceType;
}

export interface CostBreakdown {
  currency: string;
  budget_target_usd: number;
  total_estimated_usd: number;
  fuel_usd: number;
  lodging_usd: number;
  food_usd: number;
  activities_usd: number;
  contingency_usd: number;
  per_person_usd: number;
  within_budget: boolean;
  budget_delta_usd: number;
  assumptions: string[];
}

export interface AgentTraceStep {
  agent_name: string;
  role: string;
  status: "completed" | "fallback" | "skipped";
  engine: "google_adk" | "maps_mcp" | "google_maps_api" | "demo_engine";
  summary: string;
  latency_ms: number;
}

export interface StructuredTripIntent {
  origin: string;
  destination: string;
  duration_days: number;
  budget_usd: number;
  travelers: number;
  travel_style: "road_trip" | "scenic" | "foodie" | "adventure" | "cultural" | "budget" | "luxury";
  interests: string[];
  pace: "relaxed" | "balanced" | "packed";
}

export interface TripPlanResponse {
  title: string;
  natural_query: string;
  data_source: DataSourceType;
  source_label: string;
  warnings: string[];
  intent: StructuredTripIntent;
  recommended_destinations: PlaceRecommendation[];
  days: DayPlan[];
  route: RouteSummary;
  costs: CostBreakdown;
  agent_trace: AgentTraceStep[];
  highlights: string[];
}

export interface PlanTripRequest {
  prompt: string;
  origin_override?: string;
  destination_override?: string;
  duration_days_override?: number;
  budget_usd_override?: number;
  travelers_override?: number;
  interests_override?: string[];
  pace_override?: "relaxed" | "balanced" | "packed";
}

export interface ModifyItineraryResponse {
  assistant_reply: string;
  changes_applied: string[];
  updated_plan: TripPlanResponse;
  data_source: DataSourceType;
}

export interface TripMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  changes_summary: string[];
  data_source: string;
  created_at: string;
}

export interface ItineraryVersion {
  id: string;
  version_number: number;
  summary: string;
  itinerary_data: TripPlanResponse;
  created_at: string;
}

export interface SavedTripSummary {
  id: string;
  title: string;
  natural_query: string;
  origin: string;
  destination: string;
  duration_days: number;
  budget_usd: number;
  travelers: number;
  travel_style: string;
  interests: string[];
  status: "planned" | "active" | "completed";
  data_source: DataSourceType;
  created_at: string;
  updated_at: string;
}

export interface SavedTripDetail extends SavedTripSummary {
  itinerary_data: TripPlanResponse;
  messages: TripMessage[];
  versions: ItineraryVersion[];
}
