"use client";
import { useState } from "react";
import { type HistoryEntry } from "@/app/page";

export function HistoryTab({ history }: { history: HistoryEntry[] }) {
  const [open, setOpen] = useState<number | null>(null);

  if (!history.length) {
    return (
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", padding: "64px 32px", textAlign: "center" }}>
        {/* Illustrated icon */}
        <div style={{ width: 80, height: 80, borderRadius: "50%", background: "#f5f0eb", border: "2px solid #d4c9bc", display: "flex", alignItems: "center", justifyContent: "center", marginBottom: 20, fontSize: 36 }}>
          —
        </div>
        <h3 style={{ margin: "0 0 10px", fontFamily: "'Cormorant Garamond',Georgia,serif", fontSize: 26, fontWeight: 300, fontStyle: "italic", color: "#2c2218" }}>
          No Predictions Yet
        </h3>
        <p style={{ margin: "0 0 6px", fontFamily: "Inter,sans-serif", fontSize: 14, color: "#4a3f35", lineHeight: 1.6, maxWidth: 360 }}>
          Run a lead prediction in the <strong>Active Lead Prediction</strong> tab and results will appear here automatically.
        </p>
        <p style={{ margin: 0, fontFamily: "Inter,sans-serif", fontSize: 12, color: "#9a8c7e" }}>
          Each prediction saves the TCP profile, builder match, and generated email.
        </p>
        {/* Decorative divider */}
        <div style={{ width: 48, height: 2, background: "#d4c9bc", margin: "20px auto 0", borderRadius: 1 }} />
      </div>
    );
  }

  return (
    <div>
      <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between", marginBottom: 20 }}>
        <h3 style={{ margin: 0, fontFamily: "'Cormorant Garamond',Georgia,serif", fontSize: 26, fontWeight: 300, fontStyle: "italic", color: "#2c2218" }}>Previous Predictions</h3>
        <span style={{ fontFamily: "Inter,sans-serif", fontSize: 12, color: "#9a8c7e" }}>{history.length} {history.length === 1 ? "entry" : "entries"}</span>
      </div>
      {history.map((entry, i) => (
        <div key={i} className="history-item" style={{ border: "1px solid #d4c9bc", borderRadius: 10, marginBottom: 10, overflow: "hidden", transition: "box-shadow 0.15s" }}>
          <button
            onClick={() => setOpen(open === i ? null : i)}
            style={{ width: "100%", background: open === i ? "#fff" : "#faf8f5", border: "none", padding: "14px 20px", textAlign: "left", display: "flex", justifyContent: "space-between", alignItems: "center", cursor: "pointer", fontFamily: "Inter,sans-serif", transition: "background 0.15s" }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <div style={{ width: 36, height: 36, borderRadius: "50%", background: "#f5f0eb", border: "1px solid #d4c9bc", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 14, flexShrink: 0 }}>
                {entry.name.charAt(0).toUpperCase()}
              </div>
              <div>
                <p style={{ margin: "0 0 2px", fontWeight: 700, color: "#2c2218", fontSize: 14 }}>{entry.name}</p>
                <p style={{ margin: 0, color: "#9a8c7e", fontSize: 11 }}>{entry.timestamp}</p>
              </div>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              {entry.profile && (
                <span style={{ background: "#b8924a", color: "#fff", fontSize: 10, fontWeight: 700, padding: "3px 10px", borderRadius: 20, textTransform: "uppercase", letterSpacing: 0.5 }}>{entry.profile}</span>
              )}
              <span style={{ color: "#9a8c7e", fontSize: 12 }}>{open === i ? "▲" : "▼"}</span>
            </div>
          </button>

          {open === i && (
            <div style={{ background: "#fff", padding: "16px 20px", borderTop: "1px solid #d4c9bc" }}>
              <div style={{ display: "flex", gap: 32, marginBottom: 16, flexWrap: "wrap" }}>
                <div>
                  <p style={{ margin: "0 0 5px", fontSize: 10, fontWeight: 700, textTransform: "uppercase", letterSpacing: 1, color: "#9a8c7e", fontFamily: "Inter,sans-serif" }}>Recommended Builder</p>
                  <p style={{ fontFamily: "'Cormorant Garamond',Georgia,serif", fontSize: 20, fontWeight: 400, fontStyle: "italic", color: "#2c2218", margin: 0 }}>{entry.builder || "—"}</p>
                </div>
              </div>

              {entry.email && (
                <>
                  <p style={{ margin: "0 0 10px", fontSize: 10, fontWeight: 700, textTransform: "uppercase", letterSpacing: 1, color: "#9a8c7e", fontFamily: "Inter,sans-serif" }}>Generated Email</p>
                  <div style={{ border: "1px solid #d4c9bc", borderRadius: 8, overflow: "hidden" }}>
                    {/* Mail chrome */}
                    <div style={{ background: "#f0ebe4", padding: "8px 12px", borderBottom: "1px solid #d4c9bc", display: "flex", gap: 6 }}>
                      <span style={{ width: 10, height: 10, borderRadius: "50%", background: "#fc5f58", display: "inline-block" }} />
                      <span style={{ width: 10, height: 10, borderRadius: "50%", background: "#fdbc40", display: "inline-block" }} />
                      <span style={{ width: 10, height: 10, borderRadius: "50%", background: "#35c759", display: "inline-block" }} />
                    </div>
                    <iframe srcDoc={entry.email} style={{ width: "100%", height: 380, border: "none", display: "block" }} sandbox="allow-same-origin allow-popups allow-popups-to-escape-sandbox" title="Email Preview" />
                  </div>
                </>
              )}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
