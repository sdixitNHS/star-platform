"use client";
import { useState, useCallback, useEffect } from "react";
import { api, type LeadRow } from "@/lib/api";
import { TopNav } from "@/components/TopNav";
import { PhaseIndicator } from "@/components/PhaseIndicator";
import { LeadForm } from "@/components/LeadForm";
import { PredictionCard } from "@/components/PredictionCard";
import { BuilderComparisonCards } from "@/components/BuilderComparisonCards";
import { MatchStoryPanel } from "@/components/MatchStoryPanel";
import { EmailPanel } from "@/components/EmailPanel";
import { HistoryTab } from "@/components/HistoryTab";
import { MarketAnalysisTab } from "@/components/MarketAnalysisTab";
import { SkeletonCards } from "@/components/SkeletonCards";
import { BulkLeadResult, type BulkResult } from "@/components/BulkLeadResult";

type Phase = 1 | 2 | 3 | 4;
type TabId = "predict" | "history" | "market";

export interface HistoryEntry {
  name: string;
  timestamp: string;
  profile: string;
  builder: string;
  email: string;
  matched_communities: unknown;
}

type BRec = {
  best_fit?: { builder?: string; community_name?: string };
  builders?: { communities?: unknown[] }[];
};

async function processSingleLead(lead: LeadRow): Promise<Omit<BulkResult, "lead" | "processing">> {
  let builderRec: Record<string, unknown> | null = null;
  let matchStory: unknown[] = [];
  let emailHtml = "";
  let error = "";
  let marketBuilders: unknown[] = [];

  try {
    const r = await api.match.builders(lead, String(lead.State ?? ""));
    const inner = (r as unknown as { builders: unknown }).builders ?? r;
    builderRec = inner as Record<string, unknown>;
  } catch (e) {
    error = String(e);
    return { builderRec, matchStory, emailHtml, error };
  }

  try {
    const mkt = await api.market.analysis(
      String(lead.State ?? ""),
      String(lead["TCP Categorization"] ?? ""),
    );
    marketBuilders = Array.isArray(mkt.builders) ? mkt.builders : [];
  } catch { /* non-blocking */ }

  try {
    const storyRes = await api.match.story(lead, builderRec as Record<string, unknown>);
    matchStory = Array.isArray(storyRes.story) ? storyRes.story : [];
  } catch { /* non-blocking */ }

  try {
    const bRec = builderRec as BRec;
    const bestFit = bRec?.best_fit ?? {};
    const flat: unknown[] = [];
    for (const b of (bRec?.builders ?? [])) {
      flat.push(...(Array.isArray(b.communities) ? b.communities : []));
    }
    const emailRes = await api.outreach.generateEmail({
      lead_name:           String(lead.Name ?? ""),
      matched_communities: flat as Parameters<typeof api.outreach.generateEmail>[0]["matched_communities"],
      tcp_profile:         String(lead["TCP Categorization"] ?? ""),
      pred_community:      bestFit.community_name ?? "",
      builder:             bestFit.builder ?? "",
      market_builders:     marketBuilders as Parameters<typeof api.outreach.generateEmail>[0]["market_builders"],
    });
    emailHtml = emailRes.html ?? "";
  } catch (e) {
    error = `Email generation failed: ${e}`;
  }

  return { builderRec, matchStory, emailHtml, error };
}

export default function App() {
  const [phase, setPhase]           = useState<Phase>(1);
  const [tab, setTab]               = useState<TabId>("predict");
  const [leadRow, setLeadRow]       = useState<LeadRow | null>(null);
  const [builderRec, setBuilderRec] = useState<unknown>(null);
  const [matchStory, setMatchStory] = useState<unknown[]>([]);
  const [emailHtml, setEmailHtml]   = useState("");
  const [history, setHistory]       = useState<HistoryEntry[]>([]);
  const [loading, setLoading]       = useState(false);
  const [loadingMsg, setLoadingMsg] = useState("");
  const [error, setError]           = useState("");

  // Bulk-upload state
  const [bulkResults, setBulkResults]   = useState<BulkResult[]>([]);
  const [bulkProcessing, setBulkProcessing] = useState(false);
  const [bulkProgress, setBulkProgress] = useState({ current: 0, total: 0 });

  useEffect(() => { setPhase(2); }, []);

  const reset = () => {
    setPhase(2);
    setLeadRow(null); setBuilderRec(null); setMatchStory([]); setEmailHtml(""); setError("");
    setBulkResults([]); setBulkProcessing(false); setBulkProgress({ current: 0, total: 0 });
  };

  // ── Single-lead flow ──────────────────────────────────────────
  const run = useCallback(async (lead: LeadRow) => {
    // Clear any previous bulk results
    setBulkResults([]); setBulkProcessing(false);

    setError(""); setLeadRow(lead); setPhase(3);
    setLoading(true);
    setLoadingMsg("Scanning inventory for top builder matches…");

    const { builderRec: brec, matchStory: ms, emailHtml: html, error: err } =
      await processSingleLead(lead);

    if (err && !brec) { setError(err); setLoading(false); return; }

    const bRec = brec as BRec | null;
    const bestFitBuilder = bRec?.best_fit?.builder ?? "";
    if (bestFitBuilder) setLeadRow(prev => prev ? { ...prev, "Builder Name": bestFitBuilder } : prev);
    setBuilderRec(brec);
    setMatchStory(ms);
    setPhase(4);
    setEmailHtml(html);
    if (err) setError(err);

    if (html) {
      setHistory(h => [{
        name:               String(lead.Name ?? ""),
        timestamp:          new Date().toLocaleString(),
        profile:            String(lead["TCP Categorization"] ?? ""),
        builder:            bestFitBuilder,
        email:              html,
        matched_communities: (bRec?.builders ?? []).flatMap(b => b.communities ?? []),
      }, ...h]);
    }

    setLoading(false);
    setLoadingMsg("");
  }, []);

  // ── Bulk-upload flow ──────────────────────────────────────────
  const runBulk = useCallback(async (predictions: LeadRow[]) => {
    // Clear single-lead results
    setLeadRow(null); setBuilderRec(null); setMatchStory([]); setEmailHtml(""); setError("");
    setPhase(2);

    setBulkResults([]);
    setBulkProcessing(true);
    setBulkProgress({ current: 0, total: predictions.length });

    // Seed placeholder cards immediately so the user sees all leads
    setBulkResults(predictions.map(lead => ({
      lead, builderRec: null, matchStory: [], emailHtml: "", processing: true, error: "",
    })));

    for (let i = 0; i < predictions.length; i++) {
      const lead = predictions[i];
      setBulkProgress({ current: i + 1, total: predictions.length });

      const result = await processSingleLead(lead);

      setBulkResults(prev => prev.map((r, idx) =>
        idx === i ? { ...r, ...result, processing: false } : r,
      ));

      // Add completed leads to history
      if (result.emailHtml) {
        const bRec = result.builderRec as BRec | null;
        setHistory(h => [{
          name:               String(lead.Name ?? ""),
          timestamp:          new Date().toLocaleString(),
          profile:            String(lead["TCP Categorization"] ?? ""),
          builder:            bRec?.best_fit?.builder ?? "",
          email:              result.emailHtml,
          matched_communities: (bRec?.builders ?? []).flatMap(b => b.communities ?? []),
        }, ...h]);
      }
    }

    setBulkProcessing(false);
  }, []);

  const busy = loading || bulkProcessing;

  return (
    <div style={{ minHeight: "100vh", background: "#f5f0eb" }}>
      <TopNav phase={phase} onReset={reset} />

      <div style={{ maxWidth: 1200, margin: "0 auto", padding: "80px 32px 48px" }}>

        {/* Tabs */}
        <div style={{ borderBottom: "1px solid #d4c9bc", display: "flex", gap: 0, marginBottom: 28 }}>
          {([["predict","Active Lead Prediction"],["history","Historical Data"],["market","Market Analysis"]] as [TabId, string][]).map(([id, label]) => (
            <button key={id} onClick={() => setTab(id)} style={{
              background: "transparent", border: "none",
              borderBottom: tab === id ? "2px solid #b8924a" : "2px solid transparent",
              color: tab === id ? "#b8924a" : "#9a8c7e",
              fontFamily: "Inter,sans-serif", fontSize: 13, fontWeight: 600,
              textTransform: "uppercase", letterSpacing: 1, padding: "10px 22px", cursor: "pointer",
              transition: "color 0.15s",
            }}>{label}</button>
          ))}
        </div>

        {tab === "history" && <HistoryTab history={history} />}
        {tab === "market"  && <MarketAnalysisTab leadRow={leadRow} />}

        {tab === "predict" && (
          <div>
            <PhaseIndicator current={phase} />

            {/* Lead input card */}
            <div style={{ background: "#fff", border: "1px solid #d4c9bc", borderRadius: 12, padding: "24px 28px", marginBottom: 20, boxShadow: "0 1px 6px rgba(44,34,24,.06)" }}>
              <p style={{ margin: "0 0 16px", fontFamily: "Inter,sans-serif", fontSize: 10, fontWeight: 700, textTransform: "uppercase", letterSpacing: 2, color: "#9a8c7e" }}>Lead Details</p>
              <LeadForm onSubmit={run} onBulkSubmit={runBulk} disabled={busy} />
            </div>

            {/* Single-lead error */}
            {error && (
              <div style={{ background: "#fff5f5", border: "1px solid #fca5a5", borderRadius: 8, padding: "12px 16px", marginBottom: 16, color: "#b91c1c", fontSize: 13, fontFamily: "Inter,sans-serif" }}>
                {error}
              </div>
            )}

            {/* Single-lead skeleton */}
            {loading && <SkeletonCards message={loadingMsg} />}

            {/* Single-lead results */}
            {leadRow && !loading && phase >= 3 && (
              <>
                <PredictionCard lead={leadRow} />

                {builderRec && (
                  <>
                    <div style={{ display: "flex", alignItems: "center", gap: 12, margin: "32px 0 16px" }}>
                      <div style={{ flex: 1, height: 1, background: "#d4c9bc" }} />
                      <h3 style={{ margin: 0, fontFamily: "'Cormorant Garamond',Georgia,serif", fontSize: 22, fontWeight: 300, fontStyle: "italic", color: "#8a6f50", whiteSpace: "nowrap" }}>Inventory Recommendations</h3>
                      <div style={{ flex: 1, height: 1, background: "#d4c9bc" }} />
                    </div>
                    <BuilderComparisonCards builderRec={builderRec as Record<string, unknown>} />
                  </>
                )}

                {matchStory.length > 0 && (
                  <MatchStoryPanel
                    bullets={matchStory}
                    builderName={String((builderRec as BRec)?.best_fit?.builder ?? "")}
                  />
                )}

                {phase === 4 && emailHtml && (
                  <>
                    <div style={{ display: "flex", alignItems: "center", gap: 12, margin: "32px 0 16px" }}>
                      <div style={{ flex: 1, height: 1, background: "#d4c9bc" }} />
                      <h3 style={{ margin: 0, fontFamily: "'Cormorant Garamond',Georgia,serif", fontSize: 22, fontWeight: 300, fontStyle: "italic", color: "#8a6f50", whiteSpace: "nowrap" }}>Personalized Outreach</h3>
                      <div style={{ flex: 1, height: 1, background: "#d4c9bc" }} />
                    </div>
                    <EmailPanel html={emailHtml} leadName={String(leadRow.Name ?? "")} />
                  </>
                )}
              </>
            )}

            {/* ── Bulk results ── */}
            {bulkResults.length > 0 && (
              <>
                <div style={{ display: "flex", alignItems: "center", gap: 12, margin: "28px 0 20px" }}>
                  <div style={{ flex: 1, height: 1, background: "#d4c9bc" }} />
                  <h2 style={{ margin: 0, fontFamily: "'Cormorant Garamond',Georgia,serif", fontSize: 24, fontWeight: 300, fontStyle: "italic", color: "#4a3f35", whiteSpace: "nowrap" }}>
                    Bulk Results
                    {bulkProcessing && (
                      <span style={{ fontFamily: "Inter,sans-serif", fontSize: 12, fontWeight: 600, fontStyle: "normal", color: "#b8924a", marginLeft: 12 }}>
                        {bulkProgress.current} / {bulkProgress.total} processed
                      </span>
                    )}
                  </h2>
                  <div style={{ flex: 1, height: 1, background: "#d4c9bc" }} />
                </div>

                {bulkResults.map((result, i) => (
                  <BulkLeadResult key={i} result={result} index={i} />
                ))}
              </>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
