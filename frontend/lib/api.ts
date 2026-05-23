const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function req<T>(path: string, opts: RequestInit = {}): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...opts.headers },
    ...opts,
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err || `HTTP ${res.status}`);
  }
  return res.json();
}

// ── Types ─────────────────────────────────────────────────────

export type LeadRow = Record<string, string | number | boolean | null>;

export interface PredictResponse {
  predictions: LeadRow[];
  columns: string[];
  states: string[];
}

export interface Community {
  builder: string;
  community: string;
  state: string;
  price?: string;
  match_score?: number;
  url?: string;
  image?: string;
  [key: string]: unknown;
}

export interface BuilderRec {
  builder: string;
  communities_count?: number;
  match_score?: number;
  [key: string]: unknown;
}

export interface InventoryStatus {
  count: number;
  last_run: string | null;
  last_mode: string | null;
  running: boolean;
  last_error: string | null;
  interval_hrs: number;
}

// ── API calls ─────────────────────────────────────────────────

export const api = {
  health: () => req<{ status: string; inventory_count: number }>("/api/health"),

  inventory: {
    status: () => req<InventoryStatus>("/api/inventory/status"),
    refresh: (mode: "quick" | "full") => {
      const fd = new FormData();
      fd.append("mode", mode);
      return req<{ started: boolean; mode: string }>("/api/inventory/refresh", {
        method: "POST",
        headers: {},
        body: fd,
      });
    },
  },

  leads: {
    upload: (file: File) => {
      const fd = new FormData();
      fd.append("file", file);
      return req<{ rows: LeadRow[]; columns: string[] }>("/api/leads/upload", {
        method: "POST",
        headers: {},
        body: fd,
      });
    },
    predict: (file: File) => {
      const fd = new FormData();
      fd.append("file", file);
      return req<PredictResponse>("/api/leads/predict", {
        method: "POST",
        headers: {},
        body: fd,
      });
    },
  },

  match: {
    communities: (lead: LeadRow) =>
      req<{ communities: Community[] }>("/api/match/communities", {
        method: "POST",
        body: JSON.stringify({ lead }),
      }),
    builders: (lead: LeadRow, state: string) =>
      req<{ builders: BuilderRec[]; trending: BuilderRec[] }>("/api/match/builders", {
        method: "POST",
        body: JSON.stringify({ lead, state }),
      }),
    story: (lead: LeadRow, builder_rec: Record<string, unknown>) =>
      req<{ story: unknown }>("/api/match/story", {
        method: "POST",
        body: JSON.stringify({ lead, builder_rec }),
      }),
  },

  outreach: {
    generateEmail: (payload: {
      lead_name: string;
      matched_communities: Community[];
      tcp_profile: string;
      pred_community: string;
      builder: string;
      national_community?: Community;
      market_builders?: BuilderRec[];
    }) =>
      req<{ html: string }>("/api/outreach/email", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    send: (to_email: string, subject: string, html: string) =>
      req<{ sent: boolean }>("/api/outreach/send", {
        method: "POST",
        body: JSON.stringify({ to_email, subject, html }),
      }),
  },

  discovery: {
    national: (lead: LeadRow) =>
      req<{ discoveries: Community[] }>("/api/discovery/national", {
        method: "POST",
        body: JSON.stringify({ lead }),
      }),
  },

  market: {
    analysis: (state: string, tcp_profile: string) =>
      req<{ builders: BuilderRec[]; summary: { builder_count: number; community_count: number; top_cities: { city: string; count: number }[]; state: string } }>("/api/market/analysis", {
        method: "POST",
        body: JSON.stringify({ state, tcp_profile }),
      }),
  },
};
