import { type LeadRow } from "@/lib/api";

export function PredictionCard({ lead }: { lead: LeadRow }) {
  const tcp     = String(lead["TCP Categorization"] ?? lead["tcp_profile"] ?? "—");
  const builder = String(lead["Builder Name"] ?? lead["builder"] ?? "—");

  return (
    <div style={{ background: "#fff", border: "1px solid #d4c9bc", borderTop: "3px solid #b8924a", borderRadius: 10, padding: "20px 24px", marginBottom: 20 }}>
      <p style={{ margin: "0 0 14px", fontFamily: "Inter,sans-serif", fontSize: 10, fontWeight: 700, textTransform: "uppercase", letterSpacing: 2, color: "#9a8c7e" }}>ML Predicted Profile</p>
      <div style={{ display: "flex", gap: 40, flexWrap: "wrap" }}>
        <div>
          <p style={{ fontFamily: "Inter,sans-serif", fontSize: 10, fontWeight: 600, textTransform: "uppercase", letterSpacing: 1.5, color: "#9a8c7e", margin: "0 0 6px" }}>TCP Category</p>
          <span style={{ display: "inline-block", background: "#b8924a", color: "#fff", padding: "5px 14px", borderRadius: 4, fontFamily: "Inter,sans-serif", fontSize: 11, fontWeight: 700, letterSpacing: 1, textTransform: "uppercase" }}>{tcp}</span>
        </div>
        <div>
          <p style={{ fontFamily: "Inter,sans-serif", fontSize: 10, fontWeight: 600, textTransform: "uppercase", letterSpacing: 1.5, color: "#9a8c7e", margin: "0 0 6px" }}>Top Builder Match</p>
          <p style={{ fontFamily: "'Cormorant Garamond',Georgia,serif", fontSize: 22, fontWeight: 400, fontStyle: "italic", color: "#2c2218", margin: 0, lineHeight: 1.2 }}>{builder}</p>
        </div>
      </div>
    </div>
  );
}
