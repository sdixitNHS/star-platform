import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "NHS Portal V1 | Marketing Engine",
  description: "Proactive Real Estate Marketing Engine V1",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body style={{ margin: 0, background: "#f5f0eb", minHeight: "100vh" }}>
        {children}
      </body>
    </html>
  );
}
