function SkeletonLine({ w = "100%", h = 12 }: { w?: string; h?: number }) {
  return <div className="skeleton-line" style={{ width: w, height: h, borderRadius: 4 }} />;
}

function SkeletonCard() {
  return (
    <div style={{ background: "#fff", border: "1px solid #e8e0d8", borderRadius: 10, padding: 16, overflow: "hidden" }}>
      {/* Builder header */}
      <div style={{ borderBottom: "1px solid #f0ebe4", paddingBottom: 10, marginBottom: 12 }}>
        <SkeletonLine w="40%" h={9} />
        <div style={{ marginTop: 6 }}><SkeletonLine w="70%" h={16} /></div>
      </div>
      {/* Community name */}
      <SkeletonLine w="85%" h={13} />
      <div style={{ marginTop: 6 }}><SkeletonLine w="50%" h={10} /></div>
      {/* Price badge */}
      <div style={{ marginTop: 10 }}><SkeletonLine w="30%" h={20} /></div>
      {/* Tags */}
      <div style={{ display: "flex", gap: 6, marginTop: 10 }}>
        <SkeletonLine w="60px" h={20} />
        <SkeletonLine w="80px" h={20} />
        <SkeletonLine w="70px" h={20} />
      </div>
      {/* Amenities block */}
      <div style={{ marginTop: 12, background: "#faf8f5", borderLeft: "3px solid #e8e0d8", borderRadius: "0 6px 6px 0", padding: "8px 10px" }}>
        <SkeletonLine w="30%" h={9} />
        <div style={{ marginTop: 5 }}><SkeletonLine w="90%" h={11} /></div>
      </div>
      {/* CTA link */}
      <div style={{ marginTop: 12 }}><SkeletonLine w="35%" h={11} /></div>
    </div>
  );
}

export function SkeletonCards({ message }: { message?: string }) {
  return (
    <div>
      {message && (
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 20, padding: "12px 16px", background: "#fff", border: "1px solid #e8e0d8", borderRadius: 8 }}>
          <div className="spinner" />
          <p style={{ margin: 0, fontSize: 13, color: "#4a3f35", fontFamily: "Inter,sans-serif" }}>{message}</p>
        </div>
      )}
      <div className="skeleton-grid">
        <SkeletonCard />
        <SkeletonCard />
        <SkeletonCard />
      </div>
    </div>
  );
}
