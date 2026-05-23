"use client";
import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { api, type LeadRow, type Community } from "@/lib/api";

const DEMO_LEAD: LeadRow = {
  first_name: "Jordan",
  last_name: "Rivera",
  tcp_profile: "Active Adult",
  state: "TX",
  interest: "55+ community, warm weather, golf, low HOA",
};

export default function DiscoveryPage() {
  const [phase, setPhase] = useState<"idle" | "running" | "done" | "error">("idle");
  const [results, setResults] = useState<Community[]>([]);
  const [error, setError] = useState("");

  async function run() {
    setPhase("running");
    setError("");
    try {
      const res = await api.discovery.national(DEMO_LEAD);
      setResults(res.discoveries);
      setPhase("done");
    } catch (e) {
      setError(String(e));
      setPhase("error");
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">National Discovery</h1>
        <p className="text-muted-foreground text-sm mt-1">
          Google Search-grounded real-time scan across all 50 states via Gemini 2.5 Flash.
        </p>
      </div>

      <Card className="border-amber-500/30 bg-amber-500/5">
        <CardContent className="pt-4">
          <p className="text-sm text-amber-400">
            This scan takes 30–90 seconds — it searches the live web for matching communities.
          </p>
        </CardContent>
      </Card>

      <div className="flex flex-wrap gap-2">
        {Object.entries(DEMO_LEAD).map(([k, v]) => (
          <Badge key={k} variant="outline" className="text-xs">
            <span className="text-muted-foreground mr-1">{k}:</span> {String(v)}
          </Badge>
        ))}
      </div>

      {phase === "idle" && (
        <Button onClick={run}>Start National Discovery</Button>
      )}

      {phase === "running" && (
        <div className="space-y-2">
          <p className="text-sm text-muted-foreground animate-pulse">Scanning across 50 states with Gemini…</p>
          <div className="h-1.5 w-full rounded bg-border overflow-hidden">
            <div className="h-full bg-primary animate-[pulse_1.5s_ease-in-out_infinite] w-1/3 rounded" />
          </div>
        </div>
      )}

      {phase === "error" && (
        <p className="text-sm text-destructive">{error}</p>
      )}

      {phase === "done" && (
        <div className="space-y-3">
          <h2 className="font-semibold text-sm text-muted-foreground uppercase tracking-wide">
            {results.length} communities found nationally
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {results.map((c, i) => (
              <Card key={i} className="hover:border-primary/60 transition-colors">
                <CardHeader className="pb-2">
                  <div className="flex items-start justify-between gap-2">
                    <CardTitle className="text-sm leading-tight">
                      {String(c.community ?? c.name ?? "Community")}
                    </CardTitle>
                    {Boolean(c.gemini_grounded) && (
                      <Badge variant="secondary" className="text-xs shrink-0">Verified</Badge>
                    )}
                  </div>
                  <CardDescription>
                    {String(c.builder ?? "")} · {String(c.state ?? "")}
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-1 text-xs text-muted-foreground">
                  {c.price && <p>Price: {String(c.price)}</p>}
                  {c.url && (
                    <a
                      href={String(c.url)}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-primary underline underline-offset-2 hover:text-primary/80"
                    >
                      View community →
                    </a>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>

          <Button variant="outline" onClick={() => { setPhase("idle"); setResults([]); }}>
            Run again
          </Button>
        </div>
      )}
    </div>
  );
}
