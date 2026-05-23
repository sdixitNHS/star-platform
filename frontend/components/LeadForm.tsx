"use client";
import { useState } from "react";
import { api, type LeadRow } from "@/lib/api";

const AGE_OPTS = ["Under 18","18-24","25-39","40-54","55-64","65-74","75 or older"];
const INCOME_OPTS = [
  "Under $40,000 per year","$40,000 - $50,000 per year","$50,001 - $65,001 per year",
  "$65,001-75,000 per year","$75,001-$100,000 per year","$100,001-$150,000 per year",
  "$150,001-$200,000 per year","$200,001-$250,000 per year","$250,001-$400,000 per year",
  "More than $400,000 per year",
];
const KIDS_OPTS = ["None","None, but we're currently expecting","One","Two","Three","Four","Five or more"];
const MARITAL_OPTS = [
  "Married (1st marriage) or 1st domestic partnership","Single, never married",
  "Remarried or subsequent domestic partnership","Divorced","Widowed",
];

const inp: React.CSSProperties = {
  width: "100%", boxSizing: "border-box", background: "#fff", border: "1px solid #d4c9bc",
  borderRadius: 7, padding: "10px 12px", fontFamily: "Inter,sans-serif", fontSize: 13, color: "#4a3f35",
  outline: "none", transition: "border-color 0.15s",
};
const lbl: React.CSSProperties = {
  fontSize: 10, fontWeight: 700, textTransform: "uppercase", letterSpacing: 1.2,
  color: "#9a8c7e", display: "block", marginBottom: 5, fontFamily: "Inter,sans-serif",
};

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <span style={lbl}>{label}</span>
      {children}
    </div>
  );
}

function deriveTcpCategory(form: { age: string; income: string; kids: string; marital: string }): string {
  const { age, income, kids, marital } = form;

  // Economic tier — derived from income bracket
  let tier: string;
  if (income.includes("$200,001") || income.includes("$250,001") || income.includes("More than $400,000")) {
    tier = "Highly Affluent";
  } else if (income.includes("$100,001") || income.includes("$150,001")) {
    tier = "Upwardly Mobile";
  } else if (income.includes("$65,001") || income.includes("$75,001")) {
    tier = "Stable But Stagnant";
  } else {
    tier = "Limited Capacity";
  }

  // Life stage — derived from age, marital status, and children
  const isRetired    = age.includes("65") || age.includes("75");
  const isNearRetire = age.includes("55-64");
  const isMidAge     = age.includes("40-54");
  const isYoung      = age.includes("25-39");
  const isVeryYoung  = age.includes("18-24") || age.includes("Under 18");

  const hasKids     = !["None", "None, but we're currently expecting"].includes(kids);
  const isExpecting  = kids === "None, but we're currently expecting";
  const isManyKids   = kids === "Five or more";
  const isSingle     = marital.includes("Single, never married");
  const isRemarried  = marital.includes("Remarried") || marital.includes("Divorced");
  const isWidowed    = marital.includes("Widowed");
  const isMarried    = marital.includes("Married (1st");

  let lifeStage: string;

  if (isRetired) {
    lifeStage = (isSingle || isWidowed) ? "Single Retiree" : "Traditional Retiree";
  } else if (isNearRetire && !hasKids) {
    lifeStage = "Early Empty Nester";
  } else if (isManyKids) {
    lifeStage = "Multigenerational Family";
  } else if (isRemarried && hasKids) {
    lifeStage = "Blended Family";
  } else if ((isMidAge || isNearRetire) && hasKids) {
    lifeStage = "Mature Family";
  } else if (isYoung && hasKids) {
    lifeStage = "Young Family";
  } else if (isExpecting) {
    lifeStage = "Future Family";
  } else if ((isVeryYoung || isYoung) && isSingle) {
    lifeStage = "Young and Fun";
  } else if ((isMarried || isRemarried) && !hasKids) {
    lifeStage = "Independent Couple";
  } else if (isSingle) {
    lifeStage = "Independent Single";
  } else {
    lifeStage = "Young Family";
  }

  return `${tier} ${lifeStage}`;
}

export function LeadForm({ onSubmit, onBulkSubmit, disabled }: { onSubmit: (lead: LeadRow) => void; onBulkSubmit: (leads: LeadRow[]) => void; disabled: boolean }) {
  const [mode, setMode] = useState<"manual" | "upload">("manual");
  const [form, setForm] = useState({
    name: "", age: AGE_OPTS[4], income: INCOME_OPTS[5],
    kids: KIDS_OPTS[0], marital: MARITAL_OPTS[0], state: "TX",
  });
  const [btnSuccess, setBtnSuccess] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState("");

  const setF = (k: string, v: string) => setForm(f => ({ ...f, [k]: v }));

  const submit = () => {
    if (!form.name.trim() || disabled) return;
    setBtnSuccess(true);
    setTimeout(() => setBtnSuccess(false), 1500);
    onSubmit({
      Name: form.name,
      "What is your current age? Select one": form.age,
      "What is your total approximate annual household income before taxes? Select one": form.income,
      "How many children live in your household full-time? Select one": form.kids,
      "Which of the following best describes your current status? Select one": form.marital,
      State: form.state,
      "TCP Categorization": deriveTcpCategory(form),
    });
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadError("");
    setUploading(true);
    try {
      const res = await api.leads.predict(file);
      if (res.predictions.length === 0) {
        setUploadError("No leads found in the uploaded file.");
        return;
      }
      onBulkSubmit(res.predictions);
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      setUploadError(msg || "Upload failed — please check the file format.");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  return (
    <div>
      {/* Mode toggle */}
      <div style={{ display: "flex", gap: 6, marginBottom: 22 }}>
        {(["manual","upload"] as const).map(m => (
          <button
            key={m}
            onClick={() => setMode(m)}
            style={{
              background: mode === m ? "#2c2218" : "#f5f0eb",
              color: mode === m ? "#fff" : "#8a6f50",
              border: `1px solid ${mode === m ? "#2c2218" : "#d4c9bc"}`,
              borderRadius: 6, padding: "6px 16px", fontFamily: "Inter,sans-serif",
              fontSize: 12, fontWeight: 600, cursor: "pointer", transition: "all 0.15s",
            }}
          >
            {m === "manual" ? "Manual Entry" : "Bulk Upload"}
          </button>
        ))}
      </div>

      {mode === "manual" ? (
        <>
          {/* 2-column grid */}
          <div className="form-grid" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14, marginBottom: 14 }}>
            <Field label="Full Name">
              <input style={inp} placeholder="e.g. Alex Johnson" value={form.name} onChange={e => setF("name", e.target.value)}
                onKeyDown={e => e.key === "Enter" && submit()} />
            </Field>
            <Field label="Preferred State (2-letter)">
              <input style={{ ...inp, textTransform: "uppercase" }} placeholder="TX" value={form.state}
                onChange={e => setF("state", e.target.value.toUpperCase())} maxLength={2} />
            </Field>
            <Field label="Age Group">
              <select style={inp} value={form.age} onChange={e => setF("age", e.target.value)}>
                {AGE_OPTS.map(o => <option key={o}>{o}</option>)}
              </select>
            </Field>
            <Field label="Annual Household Income">
              <select style={inp} value={form.income} onChange={e => setF("income", e.target.value)}>
                {INCOME_OPTS.map(o => <option key={o}>{o}</option>)}
              </select>
            </Field>
            <Field label="Children in Household">
              <select style={inp} value={form.kids} onChange={e => setF("kids", e.target.value)}>
                {KIDS_OPTS.map(o => <option key={o}>{o}</option>)}
              </select>
            </Field>
            <Field label="Marital Status">
              <select style={inp} value={form.marital} onChange={e => setF("marital", e.target.value)}>
                {MARITAL_OPTS.map(o => <option key={o}>{o}</option>)}
              </select>
            </Field>
          </div>

          {/* Full-width CTA */}
          <button
            disabled={disabled || !form.name.trim()}
            onClick={submit}
            style={{
              width: "100%", border: "none", borderRadius: 8,
              padding: "13px 0", fontFamily: "Inter,sans-serif", fontSize: 15, fontWeight: 700,
              cursor: disabled || !form.name.trim() ? "not-allowed" : "pointer",
              letterSpacing: 0.3, transition: "all 0.2s",
              background: disabled ? "#c9b89a" : btnSuccess ? "#047857" : "#2c2218",
              color: "#fff",
              boxShadow: disabled ? "none" : "0 3px 12px rgba(44,34,24,.22)",
            }}
          >
            {btnSuccess ? "✓  Running…" : disabled ? "Processing…" : "Run Matching Engine →"}
          </button>
        </>
      ) : (
        <>
          <label style={{
            display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center",
            border: `2px dashed ${uploadError ? "#fca5a5" : "#d4c9bc"}`, borderRadius: 10,
            background: uploading ? "#f5f0eb" : "#faf8f5", padding: "40px 20px",
            cursor: uploading || disabled ? "not-allowed" : "pointer", gap: 10, transition: "border-color 0.15s",
            opacity: uploading || disabled ? 0.7 : 1,
          }}
            onMouseEnter={e => { if (!uploading && !disabled) e.currentTarget.style.borderColor = "#b8924a"; }}
            onMouseLeave={e => { e.currentTarget.style.borderColor = uploadError ? "#fca5a5" : "#d4c9bc"; }}
          >
            <span style={{ fontSize: 40 }}>{uploading ? "…" : "↑"}</span>
            <span style={{ fontFamily: "Inter,sans-serif", fontSize: 14, fontWeight: 600, color: "#4a3f35" }}>
              {uploading
                ? "Analysing file…"
                : <>Drop file here or <span style={{ color: "#b8924a", textDecoration: "underline" }}>click to browse</span></>}
            </span>
            <span style={{ fontSize: 12, color: "#9a8c7e" }}>Accepts .csv · .pdf · .docx — first row is auto-matched to a lead</span>
            <input type="file" accept=".csv,.pdf,.docx" style={{ display: "none" }} disabled={uploading || disabled} onChange={handleUpload} />
          </label>
          {uploadError && (
            <div style={{ marginTop: 10, padding: "10px 14px", background: "#fff5f5", border: "1px solid #fca5a5", borderRadius: 7, fontFamily: "Inter,sans-serif", fontSize: 13, color: "#b91c1c" }}>
              {uploadError}
            </div>
          )}
        </>
      )}
    </div>
  );
}
