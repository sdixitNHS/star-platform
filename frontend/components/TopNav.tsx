"use client";

export function TopNav({ phase, onReset }: { phase: number; onReset: () => void }) {
  return (
    <header style={{
      position: "fixed", top: 0, left: 0, right: 0, zIndex: 100,
      background: "rgba(250,248,245,0.96)", backdropFilter: "blur(8px)",
      borderBottom: "1px solid #d4c9bc", height: 60,
      display: "flex", alignItems: "center", padding: "0 32px", gap: 16,
    }}>
      {/* Brand */}
      <div style={{ display: "flex", alignItems: "center", gap: 14, flex: 1 }}>
        <img 
          src="https://newhomestar.com/hubfs/New_Home_Star_Logo_Black_RGB.png" 
          alt="New Home Star" 
          style={{ height: "20px", width: "auto", display: "block" }} 
        />
        <span style={{ fontFamily: "'Cormorant Garamond',Georgia,serif", fontSize: 22, fontWeight: 300, fontStyle: "italic", color: "#2c2218", lineHeight: 1 }}>NHS Portal</span>
        <span style={{ fontFamily: "Inter,sans-serif", fontSize: 11, color: "#8a6f50", fontWeight: 500 }}>V1</span>
      </div>

      {/* Start Over */}
      {phase > 2 && (
        <button onClick={onReset} style={{
          background: "#2c2218", color: "#fff", border: "none", borderRadius: 6,
          padding: "7px 18px", fontFamily: "Inter,sans-serif", fontSize: 12, fontWeight: 600, cursor: "pointer",
        }}>
          Start Over
        </button>
      )}
    </header>
  );
}
