import { apiRequest } from "./client";
import type { UserRole } from "@/constants/domain";

export type UserOut = {
  id: number;
  email: string;
  full_name?: string | null;
  phone?: string | null;
  avatar_url?: string | null;
  role: UserRole;
  is_active: boolean;
  rating_avg: number;
  rating_count: number;
};

export type AuditLog = {
  id: number;
  actor_user_id: number;
  actor_user_email?: string | null;
  target_user_id?: number | null;
  target_user_email?: string | null;
  action: string;
  details?: string | null;
  created_at: string;
};

export type UserListResponse = {
  items: UserOut[];
  total: number;
};

export type AuditListResponse = {
  items: AuditLog[];
  total: number;
};

export type UserRatingOut = {
  id: number;
  rater_user_id: number;
  target_user_id: number;
  score: number;
  comment?: string | null;
  created_at: string;
  updated_at: string;
};

function withQuery(path: string, query?: Record<string, string | number | boolean | undefined>) {
  if (!query) return path;
  const params = new URLSearchParams();
  Object.entries(query).forEach(([key, value]) => {
    if (value === undefined || value === null || value === "") return;
    params.set(key, String(value));
  });
  const q = params.toString();
  return q ? `${path}?${q}` : path;
}

export async function fetchMe(token: string) {
  return apiRequest<UserOut>("/api/users/me", {}, token);
}

export async function updateProfile(
  token: string,
  body: { full_name?: string; phone?: string; avatar_url?: string }
) {
  return apiRequest<UserOut>(
    "/api/users/me/profile",
    { method: "PATCH", body: JSON.stringify(body) },
    token
  );
}

export async function uploadMyAvatar(token: string, file: File) {
  const formData = new FormData();
  formData.append("avatar", file);
  return apiRequest<UserOut>(
    "/api/users/me/avatar",
    { method: "POST", body: formData },
    token
  );
}

export async function changePassword(
  token: string,
  body: { old_password: string; new_password: string }
) {
  return apiRequest<{ status: string }>(
    "/api/users/me/password",
    { method: "POST", body: JSON.stringify(body) },
    token
  );
}

export async function fetchMyStats(token: string) {
  return apiRequest<{ attended_count: number; total_spent: number }>(
    "/api/users/me/stats",
    {},
    token
  );
}

export async function adminListUsers(
  token: string,
  query?: { q?: string; role?: UserRole; is_active?: boolean; skip?: number; limit?: number }
) {
  return apiRequest<UserListResponse>(
    withQuery("/api/users/admin/users", query),
    {},
    token
  );
}

export async function usersDirectory(
  token: string,
  query?: { q?: string; role?: UserRole; is_active?: boolean; skip?: number; limit?: number }
) {
  return apiRequest<UserListResponse>(
    withQuery("/api/users/directory", query),
    {},
    token
  );
}

export async function adminUpdateRole(token: string, userId: number, role: UserRole) {
  return apiRequest<UserOut>(
    `/api/users/admin/users/${userId}/role`,
    { method: "PATCH", body: JSON.stringify({ role }) },
    token
  );
}

export async function adminUpdateActive(
  token: string,
  userId: number,
  is_active: boolean
) {
  return apiRequest<UserOut>(
    `/api/users/admin/users/${userId}/active`,
    { method: "PATCH", body: JSON.stringify({ is_active }) },
    token
  );
}

export async function managerUpdateActive(
  token: string,
  userId: number,
  is_active: boolean
) {
  return apiRequest<UserOut>(
    `/api/users/manager/users/${userId}/active`,
    { method: "PATCH", body: JSON.stringify({ is_active }) },
    token
  );
}

export async function createUserRating(
  token: string,
  body: { target_user_id: number; score: number; comment?: string }
) {
  return apiRequest<UserRatingOut>(
    "/api/users/ratings",
    { method: "POST", body: JSON.stringify(body) },
    token
  );
}

export async function adminListAudit(
  token: string,
  query?: { action?: string; q?: string; skip?: number; limit?: number }
) {
  return apiRequest<AuditListResponse>(
    withQuery("/api/users/admin/audit", query),
    {},
    token
  );
}
