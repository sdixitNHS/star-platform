"use client";
import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { api, type LeadRow, type Community } from "@/lib/api";

const DEMO_LEAD: LeadRow = {
  first_name: "Jordan",
  last_name: "Rivera",
  email: "jordan.rivera@example.com",
  tcp_profile: "Active Adult",
};

const DEMO_COMMUNITY: Community = {
  builder: "Del Webb",
  community: "Sun City Festival",
  state: "AZ",
  price: "$350k",
};

export default function OutreachPage() {
  const [phase, setPhase] = useState<"idle" | "generating" | "done" | "error">("idle");
  const [html, setHtml] = useState("");
  const [sendEmail, setSendEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [error, setError] = useState("");

  async function generate() {
    setPhase("generating");
    setError("");
    try {
      const res = await api.outreach.generateEmail({
        lead_name: `${DEMO_LEAD.first_name} ${DEMO_LEAD.last_name}`,
        matched_communities: [DEMO_COMMUNITY],
        tcp_profile: String(DEMO_LEAD.tcp_profile),
        pred_community: String(DEMO_COMMUNITY.community),
        builder: String(DEMO_COMMUNITY.builder),
      });
      setHtml(res.html);
      setPhase("done");
    } catch (e) {
      setError(String(e));
      setPhase("error");
    }
  }

  async function doSend() {
    if (!sendEmail) return;
    await api.outreach.send(sendEmail, `Your New Home Awaits, ${DEMO_LEAD.first_name}!`, html);
    setSent(true);
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Outreach</h1>
        <p className="text-muted-foreground text-sm mt-1">Generate a personalised HTML email with Anthropic Sonnet, preview it, then send.</p>
      </div>

      <div className="flex flex-wrap gap-2">
        <Badge variant="outline">Lead: Jordan Rivera</Badge>
        <Badge variant="outline">TCP: Active Adult</Badge>
        <Badge variant="outline">Builder: Del Webb</Badge>
        <Badge variant="outline">Community: Sun City Festival, AZ</Badge>
      </div>

      {phase === "idle" && (
        <Button onClick={generate}>Generate Email</Button>
      )}

      {phase === "generating" && (
        <p className="text-sm text-muted-foreground animate-pulse">Generating with Anthropic Sonnet…</p>
      )}

      {phase === "error" && (
        <p className="text-sm text-destructive">{error}</p>
      )}

      {phase === "done" && html && (
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Email Preview</CardTitle>
              <CardDescription>Rendered exactly as the recipient will see it</CardDescription>
            </CardHeader>
            <CardContent className="p-0 overflow-hidden rounded-b-xl">
              <iframe
                srcDoc={html}
                className="w-full h-[500px] border-0"
                sandbox="allow-same-origin allow-popups allow-popups-to-escape-sandbox"
                title="Email Preview"
              />
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Send Email</CardTitle>
            </CardHeader>
            <CardContent className="flex gap-3 items-center">
              <input
                type="email"
                placeholder="recipient@example.com"
                value={sendEmail}
                onChange={(e) => setSendEmail(e.target.value)}
                className="flex-1 rounded-md border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
              />
              <Button onClick={doSend} disabled={sent || !sendEmail}>
                {sent ? "Sent ✓" : "Send"}
              </Button>
            </CardContent>
          </Card>

          <div className="flex gap-3">
            <Button variant="outline" onClick={() => { setPhase("idle"); setHtml(""); setSent(false); }}>
              Regenerate
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
