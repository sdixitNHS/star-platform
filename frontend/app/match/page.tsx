"use client";
import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { api, type LeadRow, type Community, type BuilderRec } from "@/lib/api";

type Phase = "form" | "loading_communities" | "loading_builders" | "loading_story" | "communities" | "builders" | "story" | "error";

const DEMO_LEAD: LeadRow = {
  first_name: "Jordan",
  last_name: "Rivera",
  email: "jordan.rivera@example.com",
  state: "TX",
  tcp_profile: "Active Adult",
  price_range: "$300k-$450k",
  interest: "55+ community, single story, low maintenance",
};

export default function MatchPage() {
  const [phase, setPhase] = useState<Phase>("form");
  const [lead, setLead] = useState<LeadRow>(DEMO_LEAD);
  const [communities, setCommunities] = useState<Community[]>([]);
  const [builders, setBuilders] = useState<BuilderRec[]>([]);
  const [story, setStory] = useState("");
  const [error, setError] = useState("");

  async function runMatch() {
    setPhase("loading_communities");
    setError("");
    try {
      const c = await api.match.communities(lead);
      setCommunities(c.communities);
      setPhase("communities");
    } catch (e) {
      setError(String(e));
      setPhase("error");
    }
  }

  async function fetchBuilders() {
    setPhase("loading_builders");
    try {
      const b = await api.match.builders(lead, String(lead.state));
      setBuilders(b.builders);
      setPhase("builders");
    } catch (e) {
      setError(String(e));
      setPhase("error");
    }
  }

  async function fetchStory(builder: BuilderRec) {
    setPhase("loading_story");
    try {
      const s = await api.match.story(lead, builder as Record<string, unknown>);
      setStory(String(s.story ?? ""));
      setPhase("story");
    } catch (e) {
      setError(String(e));
      setPhase("error");
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Match Communities</h1>
        <p className="text-muted-foreground text-sm mt-1">AI matches a lead to builder communities in your inventory.</p>
      </div>

      {/* Lead preview / form */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">Lead Preview</CardTitle>
          <CardDescription>Using demo lead — integrate with /leads for real data</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          {Object.entries(lead).map(([k, v]) => (
            <Badge key={k} variant="outline" className="text-xs">
              <span className="text-muted-foreground mr-1">{k}:</span> {String(v)}
            </Badge>
          ))}
        </CardContent>
      </Card>

      {(phase === "form" || phase === "error") && communities.length === 0 && (
        <div className="flex gap-3">
          <Button onClick={runMatch}>Match Communities</Button>
        </div>
      )}

      {(phase === "loading_communities" || phase === "loading_builders" || phase === "loading_story") && (
        <p className="text-sm text-muted-foreground animate-pulse">Matching with AI…</p>
      )}

      {phase === "error" && (
        <p className="text-sm text-destructive">{error}</p>
      )}

      {/* Communities */}
      {communities.length > 0 && (
        <div className="space-y-3">
          <h2 className="font-semibold text-sm text-muted-foreground uppercase tracking-wide">Top Communities</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {communities.slice(0, 3).map((c, i) => (
              <Card key={i} className="hover:border-primary/60 transition-colors">
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm">{String(c.community ?? c.name ?? "Community")}</CardTitle>
                  <CardDescription>{String(c.builder ?? "")} · {String(c.state ?? "")}</CardDescription>
                </CardHeader>
                <CardContent className="space-y-2">
                  {c.price && <Badge variant="secondary">{String(c.price)}</Badge>}
                  {c.match_score != null && (
                    <p className="text-xs text-muted-foreground">Match score: {Number(c.match_score).toFixed(0)}%</p>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
          <Separator />
          <Button variant="outline" onClick={fetchBuilders} disabled={phase === "loading_builders"}>
            Compare Builders →
          </Button>
        </div>
      )}

      {/* Builders */}
      {builders.length > 0 && (
        <div className="space-y-3">
          <h2 className="font-semibold text-sm text-muted-foreground uppercase tracking-wide">Builder Comparison</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {builders.slice(0, 3).map((b, i) => (
              <Card key={i} className="cursor-pointer hover:border-primary/60 transition-colors" onClick={() => fetchStory(b)}>
                <CardHeader>
                  <CardTitle className="text-sm">{String(b.builder)}</CardTitle>
                  {b.communities_count != null && (
                    <CardDescription>{b.communities_count} communities nearby</CardDescription>
                  )}
                </CardHeader>
                <CardContent>
                  <p className="text-xs text-muted-foreground">Click to generate match story →</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}

      {/* Story */}
      {story && (
        <Card className="border-primary/30">
          <CardHeader>
            <CardTitle className="text-sm">Sales Advisor Match Story</CardTitle>
            <CardDescription>Generated by Anthropic Sonnet 4.6</CardDescription>
          </CardHeader>
          <CardContent>
            <p className="text-sm leading-relaxed whitespace-pre-line">{story}</p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
