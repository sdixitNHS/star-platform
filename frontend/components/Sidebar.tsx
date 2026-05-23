"use client";
import { useState, useEffect } from "react";
import { api, type InventoryStatus } from "@/lib/api";

function fmt(iso: string | null) {
  if (!iso) return "Never";
  try { return new Date(iso).toLocaleString("en-US", { month: "short", day: "numeric", year: "numeric", hour: "2-digit", minute: "2-digit" }); }
  catch { return iso; }
}

export function Sidebar() {
  const [status, setStatus] = useState<InventoryStatus | null>(null);
  const [expanded, setExpanded] = useState(false);

  const refresh = async () => {
    try { setStatus(await api.inventory.status()); } catch {}
  };

  useEffect(() => { refresh(); const t = setInterval(refresh, 30000); return () => clearInterval(t); }, []);

  const triggerRefresh = async (mode: "quick" | "full") => {
    try { await api.inventory.refresh(mode); refresh(); } catch {}
  };

  const s: React.CSSProperties = { fontFamily: "Inter,Helvetica,Arial,sans-serif" };

  return (
    <aside style={{ width: 240, minWidth: 240, background: "#f9f6f2", borderRight: "1px solid #d4c9bc", padding: "24px 16px", display: "flex", flexDirection: "column", gap: 0 }}>
      {/* Header */}
      <p style={{ ...s, margin: "0 0 2px", fontSize: 10, fontWeight: 800, textTransform: "uppercase", letterSpacing: 2, color: "#9a8c7e" }}>NHS App</p>
      <p style={{ ...s, margin: "0 0 18px", fontSize: 16, fontWeight: 700, color: "#2c2218" }}>Inventory Control</p>

      {/* Count chip */}
      <div style={{ background: "#f5f0eb", border: "1px solid #d4c9bc", borderRadius: 8, padding: "10px 14px", marginBottom: 12 }}>
        <p style={{ ...s, margin: "0 0 2px", fontSize: 10, fontWeight: 600, textTransform: "uppercase", letterSpacing: 1.5, color: "#9a8c7e" }}>Inventory Size</p>
        <p style={{ ...s, margin: 0, fontSize: 22, fontWeight: 700, color: "#2c2218" }}>
          {status ? status.count.toLocaleString() : "—"}
          <span style={{ fontSize: 13, fontWeight: 400, color: "#8a6f50", marginLeft: 4 }}>records</span>
        </p>
      </div>

      {/* Meta info */}
      <div style={{ ...s, fontSize: 12, color: "#4a3f35", lineHeight: 1.8, marginBottom: 12 }}>
        <b style={{ color: "#8a6f50" }}>Last refresh:</b> {fmt(status?.last_run ?? null)}<br />
        <b style={{ color: "#8a6f50" }}>Next scheduled:</b> {status ? `Every ${status.interval_hrs}h` : "—"}<br />
        <b style={{ color: "#8a6f50" }}>Mode:</b> {status?.last_mode ?? "—"}
      </div>

      {/* Error */}
      {status?.last_error && (
        <div style={{ background: "#fff7ed", border: "1px solid #fed7aa", borderRadius: 6, padding: "8px 10px", marginBottom: 10, fontSize: 11, color: "#c2410c", fontFamily: "Inter,sans-serif" }}>
          {status.last_error.slice(0, 120)}
        </div>
      )}

      {/* Running indicator */}
      {status?.running ? (
        <>
          <div style={{ background: "#f0f9ff", border: "1px solid #bae6fd", borderRadius: 6, padding: "8px 10px", marginBottom: 8, fontSize: 12, color: "#0369a1", fontFamily: "Inter,sans-serif" }}>
            {status.last_mode === "full" ? "Full Discovery" : "Quick Refresh"} in progress…
          </div>
          <button onClick={refresh} style={btnStyle("#9a8c7e")}>↻ Refresh Status</button>
        </>
      ) : (
        <>
          <button onClick={() => triggerRefresh("quick")} style={btnStyle("#b8924a")}>Quick Refresh</button>

          {/* Full discovery expander */}
          <div style={{ border: "1px solid #d4c9bc", borderRadius: 8, background: "#fff", marginTop: 8, overflow: "hidden" }}>
            <button onClick={() => setExpanded(e => !e)} style={{ width: "100%", background: "none", border: "none", padding: "10px 14px", textAlign: "left", fontFamily: "Inter,sans-serif", fontSize: 12, fontWeight: 600, color: "#4a3f35", cursor: "pointer", display: "flex", justifyContent: "space-between" }}>
              Full Market Discovery (slow) <span>{expanded ? "▲" : "▼"}</span>
            </button>
            {expanded && (
              <div style={{ padding: "0 14px 14px" }}>
                <p style={{ fontFamily: "Inter,sans-serif", fontSize: 11, color: "#6b5b4e", lineHeight: 1.6, margin: "0 0 10px" }}>
                  Searches all 50 states via DuckDuckGo + Gemini and merges new builders into inventory. Allow 2–4 hours.
                </p>
                <button onClick={() => triggerRefresh("full")} style={btnStyle("#8a6f50")}>Run Full Discovery</button>
              </div>
            )}
          </div>
        </>
      )}

      <p style={{ fontFamily: "Inter,sans-serif", fontSize: 10, color: "#9a8c7e", marginTop: 16, lineHeight: 1.5 }}>
        Auto-refresh every {status?.interval_hrs ?? 12}h. Runs silently on app startup when overdue.
      </p>
      <hr style={{ borderColor: "#d4c9bc", margin: "12px 0 0" }} />
    </aside>
  );
}

function btnStyle(bg: string): React.CSSProperties {
  return {
    width: "100%", background: bg, color: "#fff", border: "none", borderRadius: 6,
    padding: "9px 0", fontFamily: "Inter,sans-serif", fontSize: 13, fontWeight: 600,
    cursor: "pointer", marginBottom: 6, letterSpacing: 0.4,
    boxShadow: `0 2px 6px ${bg}44`,
  };
}
