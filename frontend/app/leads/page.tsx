"use client";
import { useState, useCallback } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { api, type PredictResponse } from "@/lib/api";

type Phase = "idle" | "uploading" | "done" | "error";

export default function LeadsPage() {
  const [phase, setPhase] = useState<Phase>("idle");
  const [result, setResult] = useState<PredictResponse | null>(null);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);

  const handleFile = useCallback(async (file: File) => {
    setPhase("uploading");
    setError("");
    try {
      const data = await api.leads.predict(file);
      setResult(data);
      setPhase("done");
    } catch (e) {
      setError(String(e));
      setPhase("error");
    }
  }, []);

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragging(false);
      const file = e.dataTransfer.files[0];
      if (file) handleFile(file);
    },
    [handleFile]
  );

  const onFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) handleFile(file);
  };

  const COL_LABELS: Record<string, string> = {
    tcp_profile:      "TCP Profile",
    "Builder Name":   "Builder",
    Community:        "Community",
    Division:         "Division",
    Builder_Choice_1: "Builder #1",
    Builder_Choice_2: "Builder #2",
    Builder_Choice_3: "Builder #3",
  };
  const PRIORITY_COLS = ["tcp_profile", "Builder Name", "Community", "Division", "Builder_Choice_1", "Builder_Choice_2", "Builder_Choice_3"];
  const allCols = result?.columns ?? [];
  const visibleCols = [
    ...PRIORITY_COLS.filter((c) => allCols.includes(c)),
    ...allCols.filter((c) => !PRIORITY_COLS.includes(c)),
  ].slice(0, 8);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Upload Leads</h1>
        <p className="text-muted-foreground text-sm mt-1">CSV, PDF, or DOCX — ML model scores each lead automatically.</p>
      </div>

      {/* Drop zone */}
      <label
        className={`flex flex-col items-center justify-center gap-3 border-2 border-dashed rounded-xl p-12 cursor-pointer transition-colors ${
          dragging ? "border-primary bg-primary/5" : "border-border hover:border-primary/60"
        }`}
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
      >
        <span className="text-4xl">↑</span>
        <span className="text-sm text-muted-foreground">
          Drag & drop a file or <span className="text-primary underline">click to browse</span>
        </span>
        <span className="text-xs text-muted-foreground/60">.csv · .pdf · .docx</span>
        <input type="file" accept=".csv,.pdf,.docx" className="sr-only" onChange={onFileChange} />
      </label>

      {phase === "uploading" && (
        <Card>
          <CardContent className="pt-6 space-y-3">
            <p className="text-sm text-muted-foreground">Running ML prediction…</p>
            <Progress className="h-1.5" value={null} />
          </CardContent>
        </Card>
      )}

      {phase === "error" && (
        <Card className="border-destructive">
          <CardContent className="pt-6 text-sm text-destructive">{error}</CardContent>
        </Card>
      )}

      {phase === "done" && result && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">
              {result.predictions.length} leads predicted
            </CardTitle>
            <CardDescription>
              Available states: {result.states.join(", ")}
            </CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-border">
                  {visibleCols.map((c) => (
                    <th key={c} className="text-left py-2 pr-4 text-muted-foreground font-medium">{COL_LABELS[c] ?? c}</th>
                  ))}
                  <th className="text-left py-2 pr-4 text-muted-foreground font-medium">TCP Profile</th>
                </tr>
              </thead>
              <tbody>
                {result.predictions.map((row, i) => (
                  <tr key={i} className="border-b border-border/40 hover:bg-accent/30 transition-colors">
                    {visibleCols.map((c) => (
                      <td key={c} className="py-2 pr-4 max-w-[140px] truncate">{String(row[c] ?? "—")}</td>
                    ))}
                    <td className="py-2 pr-4">
                      <Badge variant="secondary" className="whitespace-nowrap">{String(row["tcp_profile"] ?? "—")}</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>
      )}

      {phase === "done" && (
        <div className="flex justify-end">
          <Button onClick={() => { setPhase("idle"); setResult(null); }}>Upload another</Button>
        </div>
      )}
    </div>
  );
}
