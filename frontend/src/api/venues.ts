import { apiRequest } from "./client";
import type { SportType } from "@/constants/sports";

export type Venue = {
  id: number;
  name: string;
  address: string;
  city: string;
  description?: string | null;
  latitude?: string | null;
  longitude?: string | null;
  sports?: SportType[] | null;
  is_active?: boolean | null;
};

export type VenueCreate = {
  name: string;
  address: string;
  description?: string;
  latitude?: string;
  longitude?: string;
  sports?: SportType[];
  is_active?: boolean;
};

export async function fetchVenues() {
  return apiRequest<{ items: Venue[]; total: number }>("/api/venues/");
}

export async function fetchVenuesPage(query?: {
  q?: string;
  skip?: number;
  limit?: number;
}) {
  const params = new URLSearchParams();
  if (query?.q) params.set("q", query.q);
  if (query?.skip !== undefined) params.set("skip", String(query.skip));
  if (query?.limit !== undefined) params.set("limit", String(query.limit));
  const path = params.toString() ? `/api/venues/?${params.toString()}` : "/api/venues/";
  return apiRequest<{ items: Venue[]; total: number }>(path);
}

export async function createVenue(body: VenueCreate, token: string) {
  return apiRequest<Venue>(
    "/api/venues/",
    { method: "POST", body: JSON.stringify(body) },
    token
  );
}
