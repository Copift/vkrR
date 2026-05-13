import { apiRequest } from "./client.ts";
import type { SportType } from "@/constants/sports";
import type {
  EventStatus,
  PaymentStatus,
  RegistrationStatus,
} from "@/constants/domain";

export type Event = {
  id: number;
  venue_id: number;
  manager_id: number;
  title: string;
  description?: string;
  sport_type: SportType;
  start_time: string;
  end_time: string;
  price_per_person: number;
  capacity: number;
  status: EventStatus;
  moderation_reason?: string | null;
  moderation_due_at?: string | null;
  moderated_at?: string | null;
  registered_count?: number;
  my_registration_status?: RegistrationStatus | null;
};

export type EventRegistration = {
  id: number;
  event_id: number;
  user_id: number;
  user_full_name?: string | null;
  event_title?: string | null;
  event_sport_type?: SportType | null;
  event_start_time?: string | null;
  event_description?: string | null;
  status: RegistrationStatus;
  attended_at?: string | null;
  payment_status: PaymentStatus;
  paid_amount?: number | null;
  paid_at?: string | null;
  payment_note?: string | null;
  created_at: string;
};

export type EventRegistrationSummary = {
  attended_count: number;
  paid_count: number;
  unpaid_attended_count: number;
  expected_amount: number;
  collected_amount: number;
  outstanding_amount: number;
};

export type EventModerationLog = {
  id: number;
  event_id: number;
  actor_user_id?: number | null;
  actor_user_email?: string | null;
  action: string;
  reason?: string | null;
  created_at: string;
};

export type EventListResponse = {
  items: Event[];
  total: number;
};

export type EventRegistrationListResponse = {
  items: EventRegistration[];
  total: number;
  summary?: EventRegistrationSummary;
};

export type EventModerationLogListResponse = {
  items: EventModerationLog[];
  total: number;
};

type EventQuery = {
  sport_type?: SportType;
  title?: string;
  date_from?: string;
  date_to?: string;
  sort_by?: "start_time" | "price_per_person" | "capacity" | "created_at";
  sort_order?: "asc" | "desc";
  skip?: number;
  limit?: number;
  status?: EventStatus | RegistrationStatus;
};

function withQuery(path: string, query?: EventQuery) {
  if (!query) return path;
  const params = new URLSearchParams();
  Object.entries(query).forEach(([key, value]) => {
    if (value === undefined || value === null || value === "") return;
    params.set(key, String(value));
  });
  const q = params.toString();
  return q ? `${path}?${q}` : path;
}

export async function fetchEvents(query?: EventQuery, token?: string | null) {
  return apiRequest<EventListResponse>(withQuery("/api/events/", query), {}, token);
}

export async function fetchEvent(id: number, token?: string | null) {
  return apiRequest<Event>(`/api/events/${id}`, {}, token);
}

export async function registerForEvent(id: number, token: string) {
  return apiRequest<EventRegistration>(
    `/api/events/${id}/register`,
    { method: "POST" },
    token
  );
}

export async function cancelRegistrationForEvent(id: number, token: string) {
  return apiRequest<EventRegistration>(
    `/api/events/${id}/cancel`,
    { method: "POST" },
    token
  );
}

export async function fetchMyRegistrations(token: string, query?: EventQuery) {
  return apiRequest<EventRegistrationListResponse>(
    withQuery(`/api/events/me`, query),
    {},
    token
  );
}

export async function fetchManagerEvents(token: string, query?: EventQuery) {
  return apiRequest<EventListResponse>(withQuery(`/api/events/my`, query), {}, token);
}

export async function createEvent(body: any, token: string) {
  return apiRequest<Event>(
    `/api/events/`,
    { method: "POST", body: JSON.stringify(body) },
    token
  );
}

export async function fetchEventRegistrations(
  eventId: number,
  token: string,
  query?: EventQuery
) {
  return apiRequest<EventRegistrationListResponse>(
    withQuery(`/api/events/${eventId}/registrations`, query),
    {},
    token
  );
}

export async function markRegistrationAttended(
  eventId: number,
  registrationId: number,
  token: string
) {
  return apiRequest<EventRegistration>(
    `/api/events/${eventId}/registrations/${registrationId}/attend`,
    { method: "POST" },
    token
  );
}

export async function collectRegistrationPayment(
  eventId: number,
  registrationId: number,
  token: string,
  body?: { amount?: number; note?: string }
) {
  return apiRequest<EventRegistration>(
    `/api/events/${eventId}/registrations/${registrationId}/collect-payment`,
    { method: "POST", body: JSON.stringify(body || {}) },
    token
  );
}

export async function resetRegistrationPayment(
  eventId: number,
  registrationId: number,
  token: string
) {
  return apiRequest<EventRegistration>(
    `/api/events/${eventId}/registrations/${registrationId}/reset-payment`,
    { method: "POST" },
    token
  );
}

export async function managerAddRegistration(
  eventId: number,
  userId: number,
  token: string
) {
  return apiRequest<EventRegistration>(
    `/api/events/${eventId}/registrations/add`,
    { method: "POST", body: JSON.stringify({ user_id: userId }) },
    token
  );
}

export async function fetchModerationQueue(token: string, query?: EventQuery) {
  return apiRequest<EventListResponse>(
    withQuery("/api/events/moderation/queue", query),
    {},
    token
  );
}

export async function moderationApproveEvent(eventId: number, token: string) {
  return apiRequest<Event>(
    `/api/events/${eventId}/moderation/approve`,
    { method: "POST" },
    token
  );
}

export async function moderationRejectEvent(
  eventId: number,
  token: string,
  body?: { reason?: string }
) {
  return apiRequest<Event>(
    `/api/events/${eventId}/moderation/reject`,
    { method: "POST", body: JSON.stringify(body || {}) },
    token
  );
}

export async function requestModerationRecheck(eventId: number, token: string) {
  return apiRequest<Event>(
    `/api/events/${eventId}/moderation/recheck`,
    { method: "POST" },
    token
  );
}

export async function fetchEventModerationHistory(
  eventId: number,
  token: string,
  query?: EventQuery
) {
  return apiRequest<EventModerationLogListResponse>(
    withQuery(`/api/events/${eventId}/moderation/history`, query),
    {},
    token
  );
}
