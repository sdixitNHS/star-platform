const PHASES = [
  { id: 1, label: "Model Ready", sub: "ML engine loaded" },
  { id: 2, label: "Lead Input",  sub: "Enter lead details" },
  { id: 3, label: "Smart Match", sub: "AI builder matching" },
  { id: 4, label: "AI Outreach", sub: "Email generated" },
];

export function PhaseIndicator({ current }: { current: number }) {
  return (
    <div style={{ display: "flex", alignItems: "flex-start", marginBottom: 28, padding: "20px 24px", background: "#fff", borderRadius: 12, border: "1px solid #d4c9bc" }}>
      {PHASES.map((p, idx) => {
        const done   = p.id < current;
        const active = p.id === current;
        const color  = done ? "#8a6f50" : active ? "#b8924a" : "#d4c9bc";
        const textColor = done || active ? "#2c2218" : "#c9b89a";

        return (
          <div key={p.id} style={{ display: "flex", alignItems: "flex-start", flex: 1 }}>
            {/* Step */}
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", flex: "none" }}>
              {/* Circle */}
              <div style={{
                width: 40, height: 40, borderRadius: "50%",
                background: done ? "#8a6f50" : active ? "#b8924a" : "#f5f0eb",
                border: `2px solid ${color}`,
                display: "flex", alignItems: "center", justifyContent: "center",
                boxShadow: active ? "0 0 0 6px rgba(184,146,74,.15)" : "none",
                transition: "all 0.25s ease",
                flexShrink: 0,
              }}>
                {done
                  ? <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M3 8l3.5 3.5L13 5" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"/></svg>
                  : <span style={{ fontFamily: "Inter,sans-serif", fontWeight: 700, fontSize: 14, color: active ? "#fff" : "#c9b89a" }}>{p.id}</span>
                }
              </div>
              {/* Labels */}
              <p style={{ margin: "8px 0 0", fontFamily: "Inter,sans-serif", fontSize: 11, fontWeight: 700, color: textColor, textTransform: "uppercase", letterSpacing: 1, textAlign: "center", whiteSpace: "nowrap" }}>{p.label}</p>
              <p style={{ margin: "2px 0 0", fontFamily: "Inter,sans-serif", fontSize: 10, color: "#9a8c7e", textAlign: "center", whiteSpace: "nowrap" }}>{p.sub}</p>
            </div>

            {/* Connector line (between steps) */}
            {idx < PHASES.length - 1 && (
              <div style={{ flex: 1, height: 2, marginTop: 19, marginLeft: 8, marginRight: 8, background: done ? "#8a6f50" : "#e8e0d8", borderRadius: 1, transition: "background 0.4s ease" }} />
            )}
          </div>
        );
      })}
    </div>
  );
}
