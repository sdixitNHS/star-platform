import React from "react";

type Comm = {
  community_name?: string; address?: string; state?: string; city?: string;
  builder?: string; price?: string; lifestyle_tags?: string[]; amenities?: string[];
  schools?: { name?: string; type?: string; rating?: string }[];
  city_state_famous_for?: string; neighborhood_character?: string;
  commute_time?: string; local_hotspot?: string; url?: string;
};
type Builder = { builder_name?: string; communities?: Comm[]; tier?: number; is_external_competitor?: boolean; tier_label?: string };
type BuilderRec = { builders?: Builder[]; best_fit?: { builder?: string; community_name?: string; reason?: string }; mode?: string; skipped_builders?: [number, string][] };

function enc(s: string) { return encodeURIComponent(s); }

function cleanText(s: string): string {
  return s
    .replace(/~/g, "")
    .replace(/\s*—\s*/g, ", ")
    .replace(/\s*--\s*/g, ", ")
    .replace(/,\s*,/g, ",")
    .replace(/,\s*$/, "")
    .trim();
}

function CommunityMiniCard({ comm, isBest }: { comm: Comm; isBest: boolean }) {
  const price   = comm.price ?? "";
  const tags    = comm.lifestyle_tags ?? [];
  const am      = comm.amenities ?? [];
  const schools = comm.schools ?? [];
  const url     = String(comm.url ?? "").trim();

  const finalUrl = (!url || ["nan","none",""].includes(url.toLowerCase()))
    ? `https://www.google.com/search?q=${enc(`${comm.community_name ?? ""} ${comm.city ?? ""} ${comm.state ?? ""} ${comm.builder ?? ""} new homes`)}`
    : url;

  return (
    <div className="community-card" style={{
      border: isBest ? "2px solid #b8924a" : "1px solid #e0d9d0",
      boxShadow: isBest ? "0 4px 20px rgba(184,146,74,.18)" : "0 1px 4px rgba(44,34,24,.05)",
      background: isBest ? "#fffef9" : "#faf8f5",
      borderRadius: 12, padding: 16, marginBottom: 12,
      transition: "transform 0.15s ease, box-shadow 0.15s ease",
    }}>
      {/* Community name — dominant */}
      <div style={{ marginBottom: 10 }}>
        {isBest && (
          <div style={{ marginBottom: 6 }}>
            <span style={{
              display: "inline-block", background: "#b8924a", color: "#fff",
              fontSize: 9, fontWeight: 800, padding: "3px 10px", borderRadius: 20,
              letterSpacing: 1, textTransform: "uppercase",
            }}>★ Best Fit</span>
          </div>
        )}
        <h5 style={{
          margin: 0,
          fontFamily: "'Cormorant Garamond',Georgia,serif",
          fontSize: isBest ? 20 : 17,
          fontWeight: 400, fontStyle: "italic", color: "#2c2218",
          borderBottom: isBest ? "2px solid #b8924a" : "none",
          paddingBottom: isBest ? 6 : 0, display: "inline-block",
        }}>
          {comm.community_name ?? "Community"}
        </h5>
      </div>

      <p style={{ margin: "0 0 10px", color: "#9a8c7e", fontSize: 11, fontFamily: "Inter,sans-serif" }}>
        {comm.address ?? [comm.city, comm.state].filter(Boolean).join(", ") ?? ""}
      </p>

      {/* Price — prominent */}
      {price && !["contact for pricing","nan",""].includes(price.toLowerCase()) && (
        <div style={{ marginBottom: 10 }}>
          <span style={{
            background: isBest ? "rgba(184,146,74,.15)" : "#ece8e1",
            color: isBest ? "#7a5f2a" : "#6b5b4e",
            padding: "5px 12px", borderRadius: 6, fontSize: 13, fontWeight: 700,
            fontFamily: "Inter,sans-serif", display: "inline-block",
          }}>
            From {price}
          </span>
        </div>
      )}

      {/* Lifestyle tags */}
      {tags.length > 0 && (
        <div style={{ display: "flex", gap: 5, flexWrap: "wrap", marginBottom: 10 }}>
          {tags.slice(0,4).map(t => (
            <span key={t} style={{ background: "#fff", border: "1px solid #d4c9bc", color: "#6b5b4e", padding: "3px 8px", borderRadius: 4, fontSize: 10, fontWeight: 600, fontFamily: "Inter,sans-serif" }}>{t}</span>
          ))}
        </div>
      )}

      {/* Commute & hotspot */}
      {(comm.commute_time || comm.local_hotspot) && (
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 10 }}>
          {comm.commute_time && <span style={{ background: "#e8f4f0", color: "#065f46", padding: "3px 9px", borderRadius: 4, fontSize: 10, fontWeight: 600, fontFamily: "Inter,sans-serif" }}>{comm.commute_time}</span>}
          {comm.local_hotspot && <span style={{ background: "#fef3c7", color: "#92400e", padding: "3px 9px", borderRadius: 4, fontSize: 10, fontWeight: 600, fontFamily: "Inter,sans-serif" }}>{comm.local_hotspot}</span>}
        </div>
      )}

      {/* Amenities */}
      {am.length > 0 && (
        <div style={{ background: "#fff", padding: "8px 11px", borderRadius: 7, borderLeft: "3px solid #b8924a", marginBottom: 8 }}>
          <p style={{ fontSize: 9, color: "#8a6f50", margin: "0 0 3px", fontWeight: 800, textTransform: "uppercase", letterSpacing: 1, fontFamily: "Inter,sans-serif" }}>Nearby Amenities</p>
          <p style={{ fontSize: 11, color: "#4a3f35", margin: 0, fontFamily: "Inter,sans-serif", lineHeight: 1.6 }}>{am.slice(0,4).join(" · ")}</p>
        </div>
      )}

      {/* Schools */}
      {schools.length > 0 && (
        <div style={{ background: "#fff", padding: "8px 11px", borderRadius: 7, borderLeft: "3px solid #c9b89a", marginBottom: 8 }}>
          <p style={{ fontSize: 9, color: "#8a6f50", margin: "0 0 5px", fontWeight: 800, textTransform: "uppercase", letterSpacing: 1, fontFamily: "Inter,sans-serif" }}>Schools</p>
          {schools.slice(0,2).map((sc, i) => (
            <div key={i} style={{ display: "flex", justifyContent: "space-between", borderBottom: "1px solid #f0ebe4", padding: "3px 0" }}>
              <span style={{ fontSize: 11, color: "#4a3f35", fontFamily: "Inter,sans-serif" }}>{sc.name ?? ""}</span>
              <span style={{ fontSize: 11, color: "#8a6f50", fontWeight: 700, fontFamily: "Inter,sans-serif" }}>{sc.rating ?? ""}</span>
            </div>
          ))}
        </div>
      )}

      {comm.city_state_famous_for && (
        <div style={{ background: "#fff", padding: "8px 11px", borderRadius: 7, borderLeft: "3px solid #8a6f50", marginBottom: 8 }}>
          <p style={{ fontSize: 9, color: "#8a6f50", margin: "0 0 3px", fontWeight: 800, textTransform: "uppercase", letterSpacing: 1, fontFamily: "Inter,sans-serif" }}>Area Known For</p>
          <p style={{ fontSize: 11, color: "#4a3f35", margin: 0, fontFamily: "Inter,sans-serif" }}>{comm.city_state_famous_for}</p>
        </div>
      )}

      {comm.neighborhood_character && (
        <div style={{ background: "#fff", padding: "8px 11px", borderRadius: 7, borderLeft: "3px solid #9a8c7e", marginBottom: 8 }}>
          <p style={{ fontSize: 9, color: "#9a8c7e", margin: "0 0 3px", fontWeight: 800, textTransform: "uppercase", letterSpacing: 1, fontFamily: "Inter,sans-serif" }}>Neighborhood Vibe</p>
          <p style={{ fontSize: 11, color: "#4a3f35", margin: 0, lineHeight: 1.5, fontFamily: "Inter,sans-serif" }}>{comm.neighborhood_character}</p>
        </div>
      )}

      {/* CTA link — styled as button */}
      <a href={finalUrl} target="_blank" rel="noopener noreferrer" style={{
        display: "block", marginTop: 12, textAlign: "center",
        background: isBest ? "#b8924a" : "transparent",
        color: isBest ? "#fff" : "#b8924a",
        border: `1px solid ${isBest ? "#b8924a" : "#d4c9bc"}`,
        borderRadius: 6, padding: "8px 0", fontSize: 12, fontWeight: 700,
        fontFamily: "Inter,sans-serif", textDecoration: "none",
        transition: "opacity 0.15s",
      }}>
        View Community →
      </a>
    </div>
  );
}

export function BuilderComparisonCards({ builderRec }: { builderRec: Record<string, unknown> }) {
  const rec = builderRec as BuilderRec;
  // Only show NHS partner builders (tier 1 or 2, not external competitors)
  const allBuilders = rec.builders ?? [];
  const builders = allBuilders.filter(b => !b.is_external_competitor && b.tier !== 3);
  const displayBuilders = builders.length > 0 ? builders : allBuilders;
  if (!displayBuilders.length) return <p style={{ color: "#9a8c7e", fontStyle: "italic", fontSize: 13 }}>No builder recommendations at this time.</p>;

  const bestFit  = rec.best_fit ?? {};
  const bestBld  = (bestFit.builder ?? "").toLowerCase().trim();
  const bestComm = (bestFit.community_name ?? "").toLowerCase().trim();

  return (
    <div>
      {/* Fallback alert */}
      {rec.skipped_builders?.some(([r]) => r === 1) && (() => {
        const topSkip = rec.skipped_builders!.find(([r]) => r === 1)?.[1] ?? "";
        const actuals = displayBuilders.map(b => b.builder_name ?? "").filter(Boolean);
        return (
          <div style={{ background: "linear-gradient(135deg,#faf8f5,#ece8e1)", borderLeft: "4px solid #8a6f50", borderRadius: 10, padding: 20, marginBottom: 20 }}>
            <div style={{ display: "flex", alignItems: "flex-start", gap: 14 }}>
              <div style={{ background: "#8a6f50", color: "#fff", borderRadius: "50%", width: 34, height: 34, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0, fontSize: 16 }}>i</div>
              <div>
                <h4 style={{ margin: "0 0 5px", color: "#2c2218", fontSize: 14, fontWeight: 700, fontFamily: "Inter,sans-serif" }}>Smart Recommendation</h4>
                <p style={{ margin: 0, color: "#4a3f35", fontSize: 13, lineHeight: 1.6, fontFamily: "Inter,sans-serif" }}>
                  While <strong>{topSkip}</strong> is an excellent match, they currently don't have communities in this state.
                  Showing communities from <strong>{actuals.join(", ")}</strong> instead.
                </p>
              </div>
            </div>
          </div>
        );
      })()}

      {/* Builder columns */}
      <div className="builder-grid" style={{ display: "grid", gridTemplateColumns: `repeat(${Math.min(displayBuilders.length, 3)},1fr)`, gap: 20, marginBottom: 28 }}>
        {displayBuilders.map((b, i) => {
          const tierColor = b.tier === 1 ? "#b8924a" : b.tier === 3 ? "#9a8c7e" : "#8a6f50";
          const tierLabel = b.tier === 1 ? "ML Top Pick" : b.tier === 3 ? "Market Context" : "NHS Partner";
          const isBestB   = (b.builder_name ?? "").toLowerCase().trim() === bestBld;
          const tags      = [...new Set(b.communities?.flatMap(c => c.lifestyle_tags ?? []) ?? [])].slice(0,3);

          return (
            <div key={i}>
              {/* Builder header */}
              <div style={{
                border: isBestB ? `2px solid ${tierColor}` : "1px solid #d4c9bc",
                borderTop: `4px solid ${tierColor}`,
                boxShadow: isBestB ? `0 4px 16px ${tierColor}28` : "0 1px 4px rgba(44,34,24,.06)",
                background: "#fff", borderRadius: 10, padding: "14px 16px", marginBottom: 12,
              }}>
                <p style={{ margin: "0 0 3px", fontSize: 9, fontWeight: 800, textTransform: "uppercase", letterSpacing: 1.5, color: tierColor, fontFamily: "Inter,sans-serif" }}>{tierLabel}</p>
                <h4 style={{ margin: "0 0 4px", fontFamily: "'Cormorant Garamond',Georgia,serif", fontSize: 22, fontWeight: 400, fontStyle: "italic", color: "#2c2218" }}>
                  {b.builder_name ?? `Builder ${i+1}`}
                </h4>
                {isBestB && (
                  <span style={{ display: "inline-block", background: tierColor, color: "#fff", fontSize: 10, fontWeight: 700, padding: "3px 10px", borderRadius: 20, letterSpacing: 0.5, textTransform: "uppercase" }}>★ Best Fit Builder</span>
                )}
                {tags.length > 0 && (
                  <div style={{ display: "flex", gap: 4, flexWrap: "wrap", marginTop: 8 }}>
                    {tags.map(t => <span key={t} style={{ background: "#f5f0eb", color: "#6b5b4e", padding: "2px 8px", borderRadius: 4, fontSize: 10, fontWeight: 600, fontFamily: "Inter,sans-serif" }}>{t}</span>)}
                  </div>
                )}
              </div>

              {/* Community mini-cards */}
              {(b.communities ?? []).map((c, j) => (
                <CommunityMiniCard key={j} comm={c} isBest={(c.community_name ?? "").toLowerCase().trim() === bestComm} />
              ))}
            </div>
          );
        })}
      </div>

      {/* Comparison table */}
      {displayBuilders.length > 1 && (
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 14 }}>
            <div style={{ flex: 1, height: 1, background: "#d4c9bc" }} />
            <p style={{ margin: 0, fontFamily: "'Cormorant Garamond',Georgia,serif", fontSize: 18, fontWeight: 300, fontStyle: "italic", color: "#8a6f50", whiteSpace: "nowrap" }}>Side-by-Side Comparison</p>
            <div style={{ flex: 1, height: 1, background: "#d4c9bc" }} />
          </div>
          <div style={{ overflowX: "auto", border: "1px solid #d4c9bc", borderRadius: 10 }}>
            <table style={{ width: "100%", borderCollapse: "collapse" }}>
              <thead>
                <tr>
                  <th style={thStyle}>Feature</th>
                  {displayBuilders.map((b, i) => (
                    <th key={i} style={thStyle}>
                      {b.builder_name ?? `Builder ${i+1}`}
                      <span style={{ display: "inline-block", background: b.tier === 1 ? "rgba(184,146,74,.13)" : "#ece8e1", color: b.tier === 1 ? "#8a6f50" : "#9a8c7e", fontSize: 9, fontWeight: 700, padding: "1px 6px", borderRadius: 3, marginLeft: 5 }}>Tier {b.tier ?? 2}</span>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {([
                  ["Communities",   (b: Builder) => b.communities?.map(c => c.community_name ?? "").filter(Boolean).join(", ") ?? ""],
                  ["Top Amenities", (b: Builder) => b.communities?.flatMap(c => c.amenities ?? []).slice(0,3).join(", ") ?? ""],
                  ["Schools",       (b: Builder) => b.communities?.flatMap(c => c.schools ?? []).map(s => s.name ?? "").filter(Boolean).slice(0,2).join(", ") || "N/A"],
                  ["Area Known For",(b: Builder) => b.communities?.[0]?.city_state_famous_for ?? ""],
                  ["Commute",       (b: Builder) => b.communities?.[0]?.commute_time ?? "N/A"],
                ] as [string, (b: Builder) => string][]).map(([label, fn], ri) => (
                  <tr key={ri} style={{ background: ri % 2 === 0 ? "#faf8f5" : "#fff" }}>
                    <td style={labelCell}>{label}</td>
                    {displayBuilders.map((b, bi) => (
                      <td key={bi} style={dataCell}>{cleanText(fn(b))}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

const thStyle: React.CSSProperties = { padding: "11px 14px", fontSize: 12, fontWeight: 700, color: "#2c2218", background: "#faf8f5", borderRight: "1px solid #d4c9bc", textAlign: "left", fontFamily: "Inter,sans-serif" };
const labelCell: React.CSSProperties = { padding: "9px 14px", fontSize: 11, fontWeight: 700, color: "#9a8c7e", textTransform: "uppercase", borderRight: "1px solid #d4c9bc", whiteSpace: "nowrap", fontFamily: "Inter,sans-serif" };
const dataCell: React.CSSProperties = { padding: "9px 14px", fontSize: 12, color: "#4a3f35", borderRight: "1px solid #d4c9bc", fontFamily: "Inter,sans-serif", lineHeight: 1.5 };
