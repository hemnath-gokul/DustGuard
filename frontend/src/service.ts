import { useQuery } from "@tanstack/react-query";
export type User = {
  id: number;
  email: string;
  role: "user" | "analyst" | "admin";
};
export type Watch = {
  id: number;
  label: string;
  address: string;
  synced: boolean;
};
export type Status = {
  mode: "regtest" | "demo";
  fixture: string | null;
  target: string | null;
};
export type Stats = {
  height: number;
  updated: number;
  fresh: boolean;
  threshold: number;
  count: number;
  balance: number;
  held: number;
  quarantined: number;
  flagged: number;
};
export type Output = {
  key: string;
  txid: string;
  vout: number;
  seen: number;
  height: number | null;
  state: string;
  coinbase: boolean;
  sats: number;
  quarantine: number | null;
  risk: { version: string; score: number; reasons: string[] };
};
export type Notice = {
  id: number;
  wallet: number;
  message: string;
  output: string;
  created: number;
};
export type Report = {
  id: number;
  txid: string;
  status: string;
  own: boolean;
  evidence: string;
};
export type Indicator = { txid: string; reviewed: number };
export type Audit = {
  actor: number | null;
  resource: number;
  action: string;
  created: number;
  id: number;
};
export type Draft = {
  psbt: string;
  amount: number;
  fee: number;
  change: number;
  inputs: string[];
};
let refresh: Promise<unknown> | undefined;
const token = () =>
  document.cookie
    .split("; ")
    .find((v) => v.startsWith("dg_csrf="))
    ?.slice(8);
export async function api<T>(
  path: string,
  method = "GET",
  body?: unknown,
  retry = true,
): Promise<T> {
  const res = await fetch("/api/v1/" + path, {
    method,
    headers: {
      "Content-Type": "application/json",
      "X-CSRF-Token": token() ?? "",
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (
    res.status === 401 &&
    retry &&
    token() &&
    (!path.startsWith("auth/") || path === "auth/me")
  ) {
    try {
      refresh ??= api("auth/refresh", "POST", {}, false)
        .then(() => window.dispatchEvent(new Event("session-renewed")))
        .finally(() => {
          refresh = undefined;
        });
      await refresh;
      return api(path, method, body, false);
    } catch {
      window.dispatchEvent(new Event("session-ended"));
      throw new Error("Sign in again to continue.");
    }
  }
  if (res.status === 401 && !path.startsWith("auth/"))
    window.dispatchEvent(new Event("session-ended"));
  if (!res.ok)
    throw new Error(
      (await res.json().catch(() => ({}))).detail ||
        "Request failed. Try again.",
    );
  return res.json();
}
export function read<T>(path: string, enabled = true, interval = 0) {
  return useQuery({
    queryKey: [path],
    queryFn: () => api<T>(path),
    enabled,
    refetchInterval: interval || false,
    retry: false,
  });
}
export const sats = (n: number) => n.toLocaleString("en-US") + " sats";
export const short = (s: string) => s.slice(0, 10) + "…" + s.slice(-6);
export const date = (ts: number) =>
  new Date(ts * 1000).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
