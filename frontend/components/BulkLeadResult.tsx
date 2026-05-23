"use client";
import { useState } from "react";
import { type LeadRow } from "@/lib/api";
import { PredictionCard } from "./PredictionCard";
import { BuilderComparisonCards } from "./BuilderComparisonCards";
import { MatchStoryPanel } from "./MatchStoryPanel";
import { EmailPanel } from "./EmailPanel";

export type BulkResult = {
  lead: LeadRow;
  builderRec: Record<string, unknown> | null;
  matchStory: unknown[];
  emailHtml: string;
  processing: boolean;
  error: string;
};

const divider = (label: string) => (
  <div style={{ display: "flex", alignItems: "center", gap: 12, margin: "24px 0 12px" }}>
    <div style={{ flex: 1, height: 1, background: "#d4c9bc" }} />
    <h3 style={{ margin: 0, fontFamily: "'Cormorant Garamond',Georgia,serif", fontSize: 20, fontWeight: 300, fontStyle: "italic", color: "#8a6f50", whiteSpace: "nowrap" }}>{label}</h3>
    <div style={{ flex: 1, height: 1, background: "#d4c9bc" }} />
  </div>
);

export function BulkLeadResult({ result, index }: { result: BulkResult; index: number }) {
  const [expanded, setExpanded] = useState(true);
  const { lead, builderRec, matchStory, emailHtml, processing, error } = result;

  const name = String(lead.Name ?? `Lead ${index + 1}`);
  const tcp  = String(lead["TCP Categorization"] ?? "—");
  const bRec = builderRec as { best_fit?: { builder?: string }; builders?: unknown[] } | null;
  const bestBuilder = bRec?.best_fit?.builder ?? String(lead["Builder Name"] ?? "");

  return (
    <div style={{ background: "#fff", border: "1px solid #d4c9bc", borderRadius: 12, marginBottom: 24, overflow: "hidden", boxShadow: "0 1px 6px rgba(44,34,24,.06)" }}>
      {/* Collapsible header */}
      <div
        onClick={() => setExpanded(x => !x)}
        style={{ display: "flex", alignItems: "center", gap: 14, padding: "16px 24px", background: "#faf8f5", borderBottom: expanded ? "1px solid #d4c9bc" : "none", cursor: "pointer", userSelect: "none" }}
      >
        <div style={{ width: 34, height: 34, borderRadius: "50%", background: processing ? "#b8924a" : "#2c2218", display: "flex", alignItems: "center", justifyContent: "center", fontFamily: "Inter,sans-serif", fontSize: 13, fontWeight: 700, color: "#fff", flexShrink: 0 }}>
          {processing ? "…" : index + 1}
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <p style={{ margin: 0, fontFamily: "Inter,sans-serif", fontSize: 15, fontWeight: 700, color: "#2c2218" }}>{name}</p>
          <p style={{ margin: "2px 0 0", fontFamily: "Inter,sans-serif", fontSize: 12, color: "#8a6f50" }}>{tcp}</p>
        </div>
        {!processing && bestBuilder && (
          <span style={{ fontFamily: "'Cormorant Garamond',Georgia,serif", fontSize: 16, fontStyle: "italic", color: "#4a3f35", whiteSpace: "nowrap" }}>
            {bestBuilder}
          </span>
        )}
        {processing && (
          <span style={{ fontFamily: "Inter,sans-serif", fontSize: 12, color: "#b8924a" }}>Analysing…</span>
        )}
        {error && !processing && (
          <span style={{ fontFamily: "Inter,sans-serif", fontSize: 12, color: "#b91c1c" }}>{error}</span>
        )}
        <span style={{ fontSize: 12, color: "#9a8c7e", marginLeft: 4 }}>{expanded ? "▲" : "▼"}</span>
      </div>

      {expanded && (
        <div style={{ padding: "20px 24px" }}>
          <PredictionCard lead={{ ...lead, "Builder Name": bestBuilder || lead["Builder Name"] }} />

          {builderRec && (
            <>
              {divider("Inventory Recommendations")}
              <BuilderComparisonCards builderRec={builderRec} />
            </>
          )}

          {matchStory.length > 0 && (
            <MatchStoryPanel bullets={matchStory} builderName={bestBuilder} />
          )}

          {emailHtml && (
            <>
              {divider("Personalized Outreach")}
              <EmailPanel html={emailHtml} leadName={name} />
            </>
          )}

          {processing && (
            <p style={{ fontFamily: "Inter,sans-serif", fontSize: 13, color: "#9a8c7e", textAlign: "center", padding: "16px 0" }}>
              Running matching engine…
            </p>
          )}

          {error && !processing && (
            <div style={{ background: "#fff5f5", border: "1px solid #fca5a5", borderRadius: 7, padding: "10px 14px", fontFamily: "Inter,sans-serif", fontSize: 13, color: "#b91c1c" }}>
              {error}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
