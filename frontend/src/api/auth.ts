import { apiRequest, normalizeApiErrorMessage } from "./client.ts";
import type { UserRole } from "@/constants/domain";

export type UserOut = {
  id: number;
  email: string;
  full_name?: string;
  role: UserRole;
};

export async function registerUser(body: {
  email: string;
  password: string;
  full_name?: string;
  phone?: string;
}) {
  return apiRequest<UserOut>("/api/users/register", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export async function loginUser(email: string, password: string) {
  const API_URL =
    (import.meta.env.VITE_API_URL || "").trim() ||
    (typeof window !== "undefined" ? window.location.origin : "");

  const body = new URLSearchParams();
  body.append("username", email);
  body.append("password", password);

  let res: Response;
  try {
    res = await fetch(API_URL + "/api/users/login", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body,
    });
  } catch {
    throw new Error("Не удалось подключиться к серверу. Проверьте интернет и повторите попытку.");
  }

  let data: any = {};
  try {
    data = await res.json();
  } catch {}

  if (!res.ok || !(data as any).access_token) {
    throw new Error(
      normalizeApiErrorMessage((data as any)?.detail ?? data, res.status) || "Ошибка входа"
    );
  }
  return data as { access_token: string; token_type: string };
}

export async function startVkAuth() {
  return apiRequest<{ auth_url: string; state: string }>("/api/users/auth/vk/start");
}

export async function fetchVkAuthStatus() {
  return apiRequest<{ enabled: boolean; reason?: string | null; redirect_uri: string }>(
    "/api/users/auth/vk/status"
  );
}

export async function completeVkAuth(body: {
  code: string;
  state: string;
  device_id?: string;
}) {
  return apiRequest<{ access_token: string; token_type: string }>(
    "/api/users/auth/vk/callback",
    {
      method: "POST",
      body: JSON.stringify(body),
    }
  );
}

export async function completeVkAuthByAccessToken(accessToken: string) {
  return apiRequest<{ access_token: string; token_type: string }>(
    "/api/users/auth/vk/token",
    {
      method: "POST",
      body: JSON.stringify({ access_token: accessToken }),
    }
  );
}
