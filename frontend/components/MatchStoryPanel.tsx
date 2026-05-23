type Bullet = { icon?: string; label?: string; text?: string };
type Section = { builder_name?: string; tier?: number; tier_label?: string; is_external_competitor?: boolean; community_names?: string[]; bullets?: Bullet[] };

const TIER_ACCENT: Record<number, string> = { 1: "#b8924a", 2: "#8a6f50", 3: "#9a8c7e" };

// Group flat bullets by their label category for display as section headers
function groupBullets(bullets: Bullet[]): { heading: string; items: Bullet[] }[] {
  const order: string[] = [];
  const map: Record<string, Bullet[]> = {};
  for (const b of bullets) {
    const key = b.label ?? "Details";
    if (!map[key]) { map[key] = []; order.push(key); }
    map[key].push(b);
  }
  return order.map(h => ({ heading: h, items: map[h] }));
}

function SectionDivider({ label }: { label: string }) {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 10, margin: "18px 0 12px" }}>
      <div style={{ flex: 1, height: 1, background: "#ece8e1" }} />
      <span style={{ fontFamily: "Inter,sans-serif", fontSize: 9, fontWeight: 800, textTransform: "uppercase", letterSpacing: 1.5, color: "#9a8c7e", whiteSpace: "nowrap" }}>{label}</span>
      <div style={{ flex: 1, height: 1, background: "#ece8e1" }} />
    </div>
  );
}

function fixCaps(text: string): string {
  return text.replace(/\b([A-Z][A-Z\s&;]{4,}[A-Z])\b/g, (match) => {
    if (match === match.toUpperCase()) {
      return match.split(' ').map(w => w ? w.charAt(0) + w.slice(1).toLowerCase() : '').join(' ');
    }
    return match;
  });
}

export function MatchStoryPanel({ bullets, builderName }: { bullets: unknown[]; builderName: string }) {
  if (!bullets?.length) return null;

  const isNew = Array.isArray(bullets) && typeof bullets[0] === "object" && bullets[0] !== null && "builder_name" in (bullets[0] as object);

  const panelHeader = (
    <div style={{ background: "linear-gradient(135deg,#faf8f5,#f0ebe3)", padding: "22px 28px 18px", borderBottom: "1px solid #d4c9bc" }}>
      <p style={{ margin: "0 0 4px", fontSize: 9, fontWeight: 800, textTransform: "uppercase", letterSpacing: 2.5, color: "#9a8c7e", fontFamily: "Inter,sans-serif" }}>Sales Agent Briefing</p>
      <h4 style={{ margin: "0 0 4px", fontFamily: "'Cormorant Garamond',Georgia,serif", fontSize: 24, fontWeight: 300, fontStyle: "italic", color: "#2c2218", lineHeight: 1.2 }}>
        {builderName ? `Builder Match Strategy — ${builderName}` : "Builder Match Strategy"}
      </h4>
      <p style={{ margin: 0, fontSize: 12, color: "#8a6f50", fontFamily: "Inter,sans-serif" }}>Why each builder and community was selected for this TCP profile.</p>
    </div>
  );

  if (!isNew) {
    const groups = groupBullets(bullets as Bullet[]);
    return (
      <div style={{ marginTop: 28, border: "1px solid #d4c9bc", borderRadius: 14, overflow: "hidden" }}>
        {panelHeader}
        <div style={{ background: "#fff", padding: "20px 28px 26px" }}>
          {groups.map((g, gi) => (
            <div key={gi}>
              <SectionDivider label={g.heading} />
              {g.items.map((b, i) => (
                <div key={i} style={{ display: "flex", alignItems: "flex-start", gap: 12, marginBottom: 14 }}>
                  <span style={{ fontSize: 18, lineHeight: 1, flexShrink: 0, marginTop: 2 }}>•</span>
                  <p style={{ margin: 0, fontSize: 13, color: "#4a3f35", lineHeight: 1.65, fontFamily: "Inter,sans-serif" }}>{fixCaps(b.text ?? "")}</p>
                </div>
              ))}
            </div>
          ))}
        </div>
      </div>
    );
  }

  const sections = bullets as Section[];

  return (
    <div style={{ marginTop: 28, border: "1px solid #d4c9bc", borderRadius: 14, overflow: "hidden" }}>
      {panelHeader}
      <div style={{ background: "#fff", padding: "20px 28px 28px" }}>
        {sections.map((sec, i) => {
          const color  = TIER_ACCENT[sec.tier ?? 2] ?? "#9a8c7e";
          const isLast = i === sections.length - 1;
          const comms  = (sec.community_names ?? []).slice(0,3).filter(Boolean);

          // Group this section's bullets by label
          const groups = groupBullets(sec.bullets ?? []);

          return (
            <div key={i} style={{ marginBottom: isLast ? 0 : 28, paddingBottom: isLast ? 0 : 28, borderBottom: isLast ? "none" : "2px solid #f0ebe4" }}>
              {/* Builder header */}
              <div style={{ display: "flex", alignItems: "flex-start", gap: 14, marginBottom: 14 }}>
                <div style={{ width: 4, alignSelf: "stretch", background: color, borderRadius: 2, flexShrink: 0 }} />
                <div style={{ flex: 1 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 5 }}>
                    <h5 style={{ margin: 0, fontFamily: "'Cormorant Garamond',Georgia,serif", fontSize: 20, fontWeight: 400, fontStyle: "italic", color: "#2c2218" }}>
                      {sec.builder_name ?? `Builder ${i+1}`}
                    </h5>
                    {sec.tier_label && (
                      <span style={{ background: `${color}18`, color, border: `1px solid ${color}40`, fontSize: 9, fontWeight: 800, padding: "2px 8px", borderRadius: 20, letterSpacing: 1, textTransform: "uppercase" }}>{sec.tier_label}</span>
                    )}
                    {sec.is_external_competitor && (
                      <span style={{ fontSize: 10, color: "#9a8c7e", fontStyle: "italic", fontFamily: "Inter,sans-serif" }}>market context only</span>
                    )}
                  </div>
                  {comms.length > 0 && (
                    <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                      {comms.map(cn => (
                        <span key={cn} style={{ display: "inline-block", background: `${color}15`, color, border: `1px solid ${color}30`, fontSize: 10, fontWeight: 600, padding: "3px 10px", borderRadius: 20, fontFamily: "Inter,sans-serif" }}>{cn}</span>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              {/* Grouped bullets with section dividers */}
              {groups.map((g, gi) => (
                <div key={gi}>
                  <SectionDivider label={g.heading} />
                  {g.items.map((b, j) => (
                    <div key={j} style={{ display: "flex", alignItems: "flex-start", gap: 10, marginBottom: 12, paddingLeft: 14 }}>
                      <span style={{ fontSize: 14, lineHeight: 1, flexShrink: 0, marginTop: 3 }}>•</span>
                      <p style={{ margin: 0, fontSize: 13, color: "#4a3f35", lineHeight: 1.65, fontFamily: "Inter,sans-serif" }}>{fixCaps(b.text ?? "")}</p>
                    </div>
                  ))}
                </div>
              ))}
            </div>
          );
        })}
      </div>
    </div>
  );
}
