"use client";
import { useState } from "react";
import { api } from "@/lib/api";

export function EmailPanel({ html, leadName }: { html: string; leadName: string }) {
  const [email, setEmail]   = useState("");
  const [status, setStatus] = useState<"idle"|"sending"|"sent"|"error">("idle");
  const [msg, setMsg]       = useState("");

  const subject = `Exciting Home Options Available for You, ${leadName}!`;

  const send = async () => {
    if (!email) return;
    setStatus("sending");
    try {
      await api.outreach.send(email, subject, html);
      setStatus("sent"); setMsg("Email sent successfully!");
    } catch (e) { setStatus("error"); setMsg(String(e)); }
  };

  const inp: React.CSSProperties = { flex: 1, background: "#fff", border: "1px solid #d4c9bc", borderRadius: 6, padding: "9px 12px", fontFamily: "Inter,sans-serif", fontSize: 13, color: "#4a3f35", outline: "none" };

  return (
    <div>
      {/* Email preview with mail-client chrome */}
      <div style={{ border: "1px solid #d4c9bc", borderRadius: 12, overflow: "hidden", marginBottom: 20, boxShadow: "0 2px 12px rgba(44,34,24,.08)" }}>
        {/* macOS-style window chrome */}
        <div style={{ background: "#f0ebe4", padding: "10px 16px", borderBottom: "1px solid #d4c9bc", display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ width: 12, height: 12, borderRadius: "50%", background: "#fc5f58", display: "inline-block" }} />
          <span style={{ width: 12, height: 12, borderRadius: "50%", background: "#fdbc40", display: "inline-block" }} />
          <span style={{ width: 12, height: 12, borderRadius: "50%", background: "#35c759", display: "inline-block" }} />
          <span style={{ flex: 1 }} />
          <span style={{ fontFamily: "Inter,sans-serif", fontSize: 11, color: "#9a8c7e", fontWeight: 500 }}>Email Preview</span>
          <span style={{ flex: 1 }} />
        </div>

        {/* Mail header rows */}
        <div style={{ background: "#faf8f5", borderBottom: "1px solid #e8e0d8", padding: "12px 20px", fontFamily: "Inter,sans-serif", fontSize: 12 }}>
          {[
            ["From", "NHS Platform <noreply@newHomestar.ai>"],
            ["To",   email || "recipient@example.com"],
            ["Subject", subject],
          ].map(([field, value]) => (
            <div key={field} style={{ display: "flex", gap: 16, padding: "3px 0", borderBottom: "1px solid #f0ebe4" }}>
              <span style={{ color: "#9a8c7e", fontWeight: 600, width: 60, flexShrink: 0 }}>{field}</span>
              <span style={{ color: field === "Subject" ? "#2c2218" : "#4a3f35", fontWeight: field === "Subject" ? 600 : 400, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{value}</span>
            </div>
          ))}
        </div>

        {/* Email body */}
        <iframe
          srcDoc={html}
          style={{ width: "100%", height: 660, border: "none", display: "block" }}
          sandbox="allow-same-origin allow-popups allow-popups-to-escape-sandbox"
          title="Email Preview"
        />
      </div>

      {/* Send section */}
      <div style={{ background: "#fff", border: "1px solid #d4c9bc", borderRadius: 10, padding: "20px 24px" }}>
        <p style={{ margin: "0 0 14px", fontFamily: "Inter,sans-serif", fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: 2, color: "#9a8c7e" }}>Send this Email</p>
        <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
          <input
            type="email" style={inp}
            placeholder="client@example.com"
            value={email} onChange={e => setEmail(e.target.value)}
            onKeyDown={e => e.key === "Enter" && send()}
          />
          <button onClick={send} disabled={status === "sending" || status === "sent" || !email} style={{
            background: status === "sent" ? "#047857" : status === "error" ? "#b91c1c" : "#2c2218",
            color: "#fff", border: "none", borderRadius: 6, padding: "10px 24px",
            fontFamily: "Inter,sans-serif", fontSize: 13, fontWeight: 600, whiteSpace: "nowrap",
            cursor: (status === "sending" || status === "sent" || !email) ? "not-allowed" : "pointer",
            transition: "background 0.2s",
          }}>
            {status === "sending" ? "Sending…" : status === "sent" ? "✓ Sent!" : "Send Email"}
          </button>
        </div>
        {msg && (
          <p style={{ margin: "10px 0 0", fontSize: 13, color: status === "error" ? "#b91c1c" : "#047857", fontFamily: "Inter,sans-serif" }}>{msg}</p>
        )}
      </div>

      {/* Download */}
      <div style={{ marginTop: 14, display: "flex", alignItems: "center", gap: 16 }}>
        <a
          href={`data:text/html;charset=utf-8,${encodeURIComponent(html)}`}
          download={`Email_${leadName.replace(/\s+/g,"_")}.html`}
          style={{ fontFamily: "Inter,sans-serif", fontSize: 13, color: "#b8924a", fontWeight: 600, textDecoration: "none" }}
        >
          ↓ Download as HTML
        </a>
        <span style={{ color: "#d4c9bc" }}>|</span>
        <span style={{ fontFamily: "Inter,sans-serif", fontSize: 11, color: "#9a8c7e" }}>Right-click the preview to copy or print</span>
      </div>
    </div>
  );
}
