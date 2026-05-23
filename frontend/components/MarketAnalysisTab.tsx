"use client";
import { useState, useEffect } from "react";
import { api, type LeadRow } from "@/lib/api";

type MarketBuilder = {
  builder_name?: string; website?: string; state?: string; evidence?: string;
  tcp_match_score?: number; tcp_match_rationale?: string;
  communities?: { community_name?: string; city?: string; state?: string; url?: string }[];
};

function enc(s: string) { return encodeURIComponent(s); }

export function MarketAnalysisTab({ leadRow }: { leadRow: LeadRow | null }) {
  const [results, setResults]  = useState<MarketBuilder[]>([]);
  const [loading, setLoading]  = useState(false);

  useEffect(() => {
    if (!leadRow) return;
    setLoading(true);
    const state = String(leadRow.State ?? "");
    const tcp   = String(leadRow["TCP Categorization"] ?? leadRow["tcp_profile"] ?? "");
    api.market.analysis(state, tcp)
      .then(r => setResults(r.builders as MarketBuilder[]))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [leadRow]);

  const s: React.CSSProperties = { fontFamily: "Inter,Helvetica,Arial,sans-serif" };

  if (!leadRow) {
    return (
      <div style={{ background: "#faf8f5", border: "1px solid #d4c9bc", borderRadius: 12, padding: 40, textAlign: "center", marginTop: 8 }}>
        <p style={{ fontSize: 32, margin: "0 0 12px" }}>—</p>
        <p style={{ ...s, margin: "0 0 6px", fontSize: 15, fontWeight: 600, color: "#2c2218" }}>No active lead</p>
        <p style={{ ...s, margin: 0, fontSize: 13, color: "#9a8c7e" }}>Run a prediction in the <strong>Active Lead Prediction</strong> tab. Market Analysis will automatically populate from that lead's preferred state.</p>
      </div>
    );
  }

  const tcp   = String(leadRow["TCP Categorization"] ?? "");
  const state = String(leadRow.State ?? "");

  return (
    <div>
      {/* Header */}
      <div style={{ marginBottom: 24 }}>
        <p style={{ ...s, margin: "0 0 4px", fontSize: 10, fontWeight: 700, textTransform: "uppercase", letterSpacing: 2, color: "#9a8c7e" }}>Competitive Intelligence · TCP-Driven Recommendations</p>
        <h2 style={{ margin: "0 0 8px", fontFamily: "'Cormorant Garamond',Georgia,serif", fontSize: 28, fontWeight: 300, fontStyle: "italic", color: "#2c2218" }}>Market Analysis</h2>
        <p style={{ ...s, margin: 0, color: "#4a3f35", fontSize: 14, lineHeight: 1.65 }}>
          Non-partner builders and their active communities from <strong>{state}</strong>, ranked by TCP profile fit.
        </p>
      </div>

      {/* TCP banner */}
      {tcp && (
        <div style={{ background: "rgba(184,146,74,.08)", border: "1px solid rgba(184,146,74,.25)", borderRadius: 8, padding: "10px 16px", marginBottom: 16, display: "flex", alignItems: "center", gap: 10 }}>
          <span style={{ fontSize: 16 }}></span>
          <p style={{ ...s, margin: 0, fontSize: 13, color: "#4a3f35", lineHeight: 1.5 }}>
            Showing builders in <strong>{state}</strong> ranked by TCP fit for <strong>{tcp}</strong>.
          </p>
        </div>
      )}

      {loading && <p style={{ ...s, color: "#9a8c7e", fontSize: 13 }}>Loading market data…</p>}

      {!loading && results.length === 0 && (
        <div style={{ background: "#faf8f5", border: "1px solid #d4c9bc", borderRadius: 8, padding: 24, textAlign: "center" }}>
          <p style={{ ...s, margin: 0, fontSize: 14, color: "#9a8c7e", fontStyle: "italic" }}>No market builders found for this state in the Market Analysis inventory.</p>
        </div>
      )}

      {results.length > 0 && (
        <div style={{ display: "grid", gridTemplateColumns: `repeat(${Math.min(results.length, 3)},1fr)`, gap: 16 }}>
          {results.map((b, i) => {
            const score = b.tcp_match_score ?? 50;
            const color = score >= 75 ? "#b8924a" : score >= 55 ? "#8a6f50" : "#9a8c7e";
            const label = score >= 75 ? "Strong TCP Match" : score >= 55 ? "Good TCP Match" : "Market Context";

            return (
              <div key={i}>
                {/* Builder card */}
                <div style={{ background: "#fff", border: "1px solid #d4c9bc", borderTop: `3px solid ${color}`, borderRadius: 10, padding: "14px 16px", marginBottom: 10, boxShadow: "0 2px 8px rgba(44,34,24,.06)" }}>
                  <p style={{ ...s, margin: "0 0 2px", fontSize: 10, fontWeight: 700, textTransform: "uppercase", letterSpacing: 1.2, color: "#9a8c7e" }}>Market Builder · {b.state ?? state}</p>
                  <h4 style={{ margin: "0 4px 4px 0", fontFamily: "'Cormorant Garamond',Georgia,serif", fontSize: 20, fontWeight: 400, fontStyle: "italic", color: "#2c2218", display: "inline" }}>{b.builder_name ?? "Builder"}</h4>
                  <span style={{ display: "inline-block", background: `rgba(${color === "#b8924a" ? "184,146,74" : color === "#8a6f50" ? "138,111,80" : "154,140,126"},.10)`, border: `1px solid ${color}`, color, fontSize: 9, fontWeight: 800, letterSpacing: ".8px", textTransform: "uppercase", padding: "2px 8px", borderRadius: 20, marginLeft: 6 }}>{label}</span>
                  {b.website?.startsWith("http") && (
                    <a href={b.website} target="_blank" rel="noopener noreferrer" style={{ ...s, fontSize: 11, color: "#b8924a", textDecoration: "none", fontWeight: 600, display: "inline-block", marginTop: 8 }}>Visit Website →</a>
                  )}
                </div>

                {/* TCP rationale */}
                {b.tcp_match_rationale && (
                  <div style={{ background: `rgba(${color === "#b8924a" ? "184,146,74" : "138,111,80"},.08)`, borderLeft: `3px solid ${color}`, borderRadius: "0 8px 8px 0", padding: "11px 14px", marginBottom: 10 }}>
                    <p style={{ ...s, margin: "0 0 3px", fontSize: 9, fontWeight: 800, textTransform: "uppercase", letterSpacing: 1, color }}>Why Recommended for This TCP</p>
                    <p style={{ ...s, margin: 0, fontSize: 12, color: "#4a3f35", lineHeight: 1.6 }}>{b.tcp_match_rationale}</p>
                  </div>
                )}

                {/* Communities */}
                <p style={{ ...s, margin: "0 0 6px", fontSize: 9, fontWeight: 700, textTransform: "uppercase", letterSpacing: 1.5, color: "#9a8c7e" }}>Active Communities</p>
                {(b.communities ?? []).slice(0,3).map((c, j) => {
                  const loc = [c.city, c.state].filter(Boolean).join(", ");
                  const url = String(c.url ?? "").trim();
                  const finalUrl = (!url || ["nan","none",""].includes(url.toLowerCase()))
                    ? `https://www.google.com/search?q=${enc(`${c.community_name ?? ""} ${c.city ?? ""} ${c.state ?? ""} ${b.builder_name ?? ""} new homes`)}`
                    : url;
                  return (
                    <div key={j} style={{ background: "#faf8f5", border: "1px solid #d4c9bc", borderRadius: 8, padding: "11px 14px", marginBottom: 8 }}>
                      <h5 style={{ margin: "0 0 3px", fontFamily: "'Cormorant Garamond',Georgia,serif", fontSize: 14, fontWeight: 400, fontStyle: "italic", color: "#2c2218" }}>{c.community_name ?? "Community"}</h5>
                      {loc && <p style={{ ...s, margin: "0 0 6px", fontSize: 11, color: "#9a8c7e" }}>{loc}</p>}
                      <a href={finalUrl} target="_blank" rel="noopener noreferrer" style={{ ...s, fontSize: 11, color: "#b8924a", textDecoration: "none", fontWeight: 600 }}>View Community →</a>
                    </div>
                  );
                })}
              </div>
            );
          })}
        </div>
      )}

      {/* Disclaimer */}
      <div style={{ marginTop: 14, padding: "10px 16px", background: "#faf8f5", border: "1px solid #d4c9bc", borderRadius: 6 }}>
        <p style={{ ...s, margin: 0, fontSize: 12, color: "#9a8c7e" }}>
          <strong style={{ color: "#8a6f50" }}>Note:</strong> These builders are sourced from the Market Analysis inventory and are <strong>not NHS partner clients</strong>. Shown for competitive awareness only.
        </p>
      </div>
    </div>
  );
}
