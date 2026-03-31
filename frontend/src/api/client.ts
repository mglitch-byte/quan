import type { AuthSession, LoginResponse } from "../types/auth";
import type { BacktestResponse, DashboardSnapshot } from "../types/local";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? window.location.origin;
const SESSION_STORAGE_KEY = "quant_admin_session";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit, token?: string): Promise<T> {
  const headers = new Headers(init?.headers);
  headers.set("Content-Type", "application/json");
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers,
    ...init,
  });

  if (!response.ok) {
    throw new ApiError(`Request failed: ${response.status}`, response.status);
  }

  return response.json() as Promise<T>;
}

export function getApiBaseUrl(): string {
  return API_BASE_URL;
}

export function getDashboardWsUrl(token: string): string {
  const url = new URL("/api/dashboard/stream", API_BASE_URL);
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  url.searchParams.set("token", token);
  return url.toString();
}

export function fetchOverview(token: string): Promise<DashboardSnapshot> {
  return request<DashboardSnapshot>("/api/dashboard/overview", undefined, token);
}

export function controlRuntime(
  action: "start" | "stop" | "kill-switch" | "reset-kill-switch",
  token: string,
): Promise<DashboardSnapshot> {
  return request<DashboardSnapshot>(`/api/control/${action}`, { method: "POST" }, token);
}

export function runBacktest(token: string): Promise<BacktestResponse> {
  return request<BacktestResponse>("/api/backtest/run", {
    method: "POST",
    body: JSON.stringify({}),
  }, token);
}

export function login(email: string, password: string): Promise<LoginResponse> {
  return request<LoginResponse>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export function persistSession(session: AuthSession): void {
  localStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(session));
}

export function getStoredSession(): AuthSession | null {
  const raw = localStorage.getItem(SESSION_STORAGE_KEY);
  if (!raw) {
    return null;
  }
  try {
    const session = JSON.parse(raw) as AuthSession;
    if (session.expiresAt * 1000 < Date.now()) {
      clearStoredSession();
      return null;
    }
    return session;
  } catch {
    clearStoredSession();
    return null;
  }
}

export function clearStoredSession(): void {
  localStorage.removeItem(SESSION_STORAGE_KEY);
}
