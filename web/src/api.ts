import type { components } from "./schema";
export type Profile = components["schemas"]["Actor"];
export type Reading = components["schemas"]["Measurement"];
export type Page = components["schemas"]["Page"];
export class ApiError extends Error {
  constructor(readonly status: number) {
    super("Request failed");
  }
}
export async function api<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const res = await fetch("/api/v1" + path, {
    credentials: "same-origin",
    cache: "no-store",
    signal: AbortSignal.timeout(10000),
    ...options,
  });
  if (!res.ok) throw new ApiError(res.status);
  return res.status === 204 ? (undefined as T) : res.json();
}
export async function signIn(username: string, password: string) {
  const { token } = await api<{ token: string }>("/auth/challenge");
  await api<void>("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRF-Token": token },
    body: JSON.stringify({ username, password }),
  });
}
export function sessionChanged() {
  if ("BroadcastChannel" in window) {
    const channel = new BroadcastChannel("healthbridge-session");
    channel.postMessage("refresh");
    channel.close();
  }
}
